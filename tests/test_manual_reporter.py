"""Tests for the Manual Issue Reporter backend and WebSocket API."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from custom_components.ha_sentinel.const import CONF_DRY_RUN
from custom_components.ha_sentinel.manual_reporter import (
    async_build_manual_preview,
    async_get_target_forms,
    async_submit_manual_issue,
)
from custom_components.ha_sentinel.models import TargetInfo
from custom_components.ha_sentinel.redactor import SecretRedactor

from .conftest import REPO_TEMPLATE_BUG_YML


def _make_coord(hass, *, dry_run: bool = False) -> MagicMock:
    target = TargetInfo(
        target_key="integration:aegisbot",
        kind="integration",
        identifier="aegisbot",
        short_name="aegisbot",
        name="AegisBot",
        version="1.2.3",
        repo_owner="FaserF",
        repo_name="ha-aegisbot",
        repo_url="https://github.com/FaserF/ha-aegisbot",
        channel="stable",
        domain="aegisbot",
    )
    coord = MagicMock()
    coord.entry = SimpleNamespace(data={CONF_DRY_RUN: dry_run}, options={})
    coord.targets = {target.target_key: target}
    coord.redactor = SecretRedactor(hass)
    coord.stats = MagicMock(issues_created=0, last_issue_url="")
    coord.get_recent_logs = MagicMock(
        return_value=[
            "[2026-12-15T10:00:00Z] [ERROR] [custom_components.aegisbot] Token ghp_1234567890abcdef1234567890abcdef1234 failed"
        ]
    )
    coord.github = MagicMock()
    coord.github.async_fetch_issue_forms = AsyncMock(
        return_value=[
            {
                "name": "bug_report.yml",
                "path": ".github/ISSUE_TEMPLATE/bug_report.yml",
                "content": REPO_TEMPLATE_BUG_YML,
            }
        ]
    )
    coord.github.async_search_issues = AsyncMock(return_value=[])
    coord.github.async_create_issue = AsyncMock(
        return_value={
            "number": 42,
            "html_url": "https://github.com/FaserF/ha-aegisbot/issues/42",
        }
    )
    return coord


async def test_get_target_forms_parses_and_prefills(hass) -> None:
    """Modern YAML Issue Forms are parsed and prefilled with target context."""
    coord = _make_coord(hass)
    with patch(
        "custom_components.ha_sentinel.manual_reporter.async_get_system_info",
        return_value={"hassio": True, "installation_type": "Home Assistant OS"},
    ):
        res = await async_get_target_forms(hass, coord, "integration:aegisbot")

    assert res["has_modern_forms"] is True
    assert len(res["forms"]) == 1
    form = res["forms"][0]
    assert form["name"]
    fields_by_id = {f["id"]: f for f in form["fields"]}
    assert "version" in fields_by_id or "ha_version" in fields_by_id


async def test_get_target_forms_fallback_when_no_yaml(hass) -> None:
    """Targets without modern YAML forms return has_modern_forms=False."""
    coord = _make_coord(hass)
    coord.github.async_fetch_issue_forms = AsyncMock(return_value=[])
    with patch(
        "custom_components.ha_sentinel.manual_reporter.async_get_system_info",
        return_value={"hassio": False, "installation_type": "Home Assistant Container"},
    ):
        res = await async_get_target_forms(hass, coord, "integration:aegisbot")

    assert res["has_modern_forms"] is False
    assert res["forms"] == []


async def test_build_preview_redacts_and_attaches_diag_and_env(hass) -> None:
    """Preview redacts secrets in logs/body and includes optional diagnostics & env."""
    coord = _make_coord(hass)
    payload = {
        "target_key": "integration:aegisbot",
        "title": "[Bug]: Startup failure",
        "labels": ["bug"],
        "fields": [
            {
                "id": "what_happened",
                "type": "textarea",
                "label": "What happened?",
                "render": "",
            },
        ],
        "values": {
            "what_happened": "Crashed with secret ghp_1234567890abcdef1234567890abcdef1234"
        },
        "include_diagnostics": True,
        "include_environment": True,
    }
    with patch(
        "custom_components.ha_sentinel.manual_reporter.async_get_system_info",
        return_value={"hassio": True, "installation_type": "Home Assistant OS"},
    ):
        preview = await async_build_manual_preview(hass, coord, payload)

    assert preview["leak_guard_passed"] is True
    assert preview["replacements_count"] >= 2
    assert "ghp_1234567890abcdef1234567890abcdef1234" not in preview["body"]
    assert "<details>" in preview["body"]
    assert "### Environment" in preview["body"]
    assert "Home Assistant OS" in preview["body"]


async def test_submit_manual_issue_blocks_in_dry_run_and_submits_live(hass) -> None:
    """Dry-run mode blocks submission; live mode creates the GitHub issue."""
    dry_coord = _make_coord(hass, dry_run=True)
    payload = {
        "target_key": "integration:aegisbot",
        "title": "[Bug]: Test issue",
        "values": {"description": "Something broke"},
        "include_diagnostics": False,
        "include_environment": False,
    }
    with pytest.raises(ValueError, match="Dry-run mode"):
        await async_submit_manual_issue(hass, dry_coord, payload)

    live_coord = _make_coord(hass, dry_run=False)
    res = await async_submit_manual_issue(hass, live_coord, payload)
    assert res["ok"] is True
    assert res["issue_number"] == 42
    assert live_coord.stats.issues_created == 1
    live_coord.github.async_create_issue.assert_awaited_once()

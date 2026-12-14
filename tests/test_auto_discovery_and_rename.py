"""Tests for automatic integration discovery on config-entry changes and renamed GitHub repo resolution."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest

from custom_components.issue_reporter.const import (
    CONF_OWNER_FILTER_MODE,
    CONF_TARGET_OVERRIDES,
    OWNER_FILTER_SELF,
    TARGET_INTEGRATION,
)
from custom_components.issue_reporter.discovery import async_resolve_renamed_repos
from custom_components.issue_reporter.models import TargetInfo


@pytest.mark.asyncio
async def test_resolve_renamed_repo_updates_target_to_canonical_url() -> None:
    """When GitHub redirects FaserF/ha-fints -> FaserF/ha-finance-hub, target metadata auto-updates."""
    target = TargetInfo(
        target_key=f"{TARGET_INTEGRATION}:finance_hub",
        kind=TARGET_INTEGRATION,
        identifier="finance_hub",
        short_name="finance_hub",
        name="Finance & Banking Hub",
        version="1.0.0",
        repo_owner="FaserF",
        repo_name="ha-fints",
        repo_url="https://github.com/FaserF/ha-fints",
        owner_matched=True,
        enabled=True,
    )
    github_client = MagicMock()
    github_client.async_get_repo_info = AsyncMock(
        return_value={
            "full_name": "FaserF/ha-finance-hub",
            "html_url": "https://github.com/FaserF/ha-finance-hub",
            "has_issues": True,
            "archived": False,
        }
    )

    renamed = await async_resolve_renamed_repos(
        {target.target_key: target},
        github_client,
        {CONF_OWNER_FILTER_MODE: OWNER_FILTER_SELF},
        authenticated_owner="FaserF",
    )

    assert renamed == {
        f"{TARGET_INTEGRATION}:finance_hub": (
            "FaserF/ha-fints",
            "FaserF/ha-finance-hub",
        )
    }
    assert target.repo_owner == "FaserF"
    assert target.repo_name == "ha-finance-hub"
    assert target.repo_url == "https://github.com/FaserF/ha-finance-hub"
    assert target.enabled is True


@pytest.mark.asyncio
async def test_persist_renamed_overrides_updates_stored_repo_override() -> None:
    """Stored repo_override pointing to FaserF/ha-fints is persisted to FaserF/ha-finance-hub."""
    from custom_components.issue_reporter.coordinator import IssueReporterCoordinator

    coord = object.__new__(IssueReporterCoordinator)
    coord.config = {
        CONF_TARGET_OVERRIDES: {
            "integration:finance_hub": {"repo_override": "FaserF/ha-fints"}
        }
    }
    coord.entry = MagicMock()
    coord.entry.options = dict(coord.config)
    coord.hass = MagicMock()

    coord._persist_renamed_overrides(
        {"integration:finance_hub": ("FaserF/ha-fints", "FaserF/ha-finance-hub")}
    )

    coord.hass.config_entries.async_update_entry.assert_called_once()
    _, kwargs = coord.hass.config_entries.async_update_entry.call_args
    assert (
        kwargs["options"][CONF_TARGET_OVERRIDES]["integration:finance_hub"][
            "repo_override"
        ]
        == "FaserF/ha-finance-hub"
    )

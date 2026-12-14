"""Tests for root-cause classification, adaptive learning, ecosystem correlation, and multi-template selection."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from homeassistant.core import HomeAssistant

from custom_components.ha_sentinel.classifier import (
    CATEGORY_CODE_BUG,
    CATEGORY_LOCAL_INSTANCE,
    CATEGORY_NETWORK,
    CATEGORY_UPSTREAM_DEPENDENCY,
    classify_log_event,
)
from custom_components.ha_sentinel.ecosystem import (
    async_collect_ecosystem_context,
    find_companion_targets,
)
from custom_components.ha_sentinel.learning import AdaptiveLearningEngine
from custom_components.ha_sentinel.models import LogEvent, TargetInfo
from custom_components.ha_sentinel.redactor import PrivacyRedactor
from custom_components.ha_sentinel.template_engine import _select_bug_template


def test_multi_class_root_cause_classifier() -> None:
    """Distinguish code bugs, local instance errors, network errors, and upstream dependency issues."""
    code_ev = LogEvent(
        target_key="integration:openwrt",
        kind="integration",
        logger_name="custom_components.openwrt",
        severity="ERROR",
        levelno=40,
        message="KeyError: 'assoclist'",
        traceback='File "/config/custom_components/openwrt/coordinator.py", line 88',
        exception_type="KeyError",
    )
    res_code = classify_log_event(code_ev)
    assert res_code.category == CATEGORY_CODE_BUG
    assert res_code.should_report_github is True

    local_ev = LogEvent(
        target_key="integration:whatsapp",
        kind="integration",
        logger_name="custom_components.whatsapp",
        severity="ERROR",
        levelno=40,
        message="OSError: [Errno 28] No space left on device",
        exception_type="OSError",
    )
    res_local = classify_log_event(local_ev)
    assert res_local.category == CATEGORY_LOCAL_INSTANCE
    assert res_local.should_report_github is False
    assert "disk space" in res_local.local_action_hint.lower()

    net_ev = LogEvent(
        target_key="integration:openwrt",
        kind="integration",
        logger_name="custom_components.openwrt",
        severity="ERROR",
        levelno=40,
        message="ClientConnectorError: Cannot connect to host 192.168.1.1",
        exception_type="ClientConnectorError",
    )
    res_net = classify_log_event(net_ev)
    assert res_net.category == CATEGORY_NETWORK
    assert res_net.should_report_github is False

    baileys_ev = LogEvent(
        target_key="integration:whatsapp",
        kind="integration",
        logger_name="custom_components.whatsapp",
        severity="ERROR",
        levelno=40,
        message="Baileys Stream Errored (restartRequired) statusCode=515",
        exception_type="RuntimeError",
    )
    res_up = classify_log_event(baileys_ev)
    assert res_up.category == CATEGORY_UPSTREAM_DEPENDENCY
    assert res_up.should_report_github is True


def test_adaptive_learning_dismissal_and_github_outcome() -> None:
    """Adaptive learning suppresses after repeated dismissals or invalid GitHub closes."""
    engine = AdaptiveLearningEngine()
    ev = LogEvent(
        target_key="integration:openwrt",
        kind="integration",
        logger_name="custom_components.openwrt",
        severity="ERROR",
        levelno=40,
        message="Unexpected response from router 192.168.1.1",
        exception_type="RuntimeError",
    )
    assert engine.is_suppressed(ev) is None
    r1 = engine.record_dismissal("integration:openwrt", ev.message, "RuntimeError")
    assert r1.suppressed is False
    r2 = engine.record_dismissal("integration:openwrt", ev.message, "RuntimeError")
    assert r2.suppressed is True
    assert engine.is_suppressed(ev) is not None

    # GitHub not_planned close teaches suppression
    r_gh = engine.record_github_outcome(
        "integration:whatsapp",
        "QR code expired",
        state_reason="not_planned",
        labels=["invalid"],
    )
    assert r_gh is not None and r_gh.suppressed is True
    assert engine.delete_rule(r2.signature) is True
    engine.clear_all()
    assert len(engine.rules) == 0


async def test_ecosystem_whatsapp_baileys_correlation_and_redaction(
    hass: HomeAssistant,
) -> None:
    """Paired integration + add-on collects redacted companion logs (e.g. WhatsApp + Baileys)."""
    wa_int = TargetInfo(
        target_key="integration:whatsapp",
        kind="integration",
        identifier="whatsapp",
        short_name="whatsapp",
        name="WhatsApp",
        version="1.2.0",
        repo_owner="FaserF",
        repo_name="ha-whatsapp",
        repo_url="https://github.com/FaserF/ha-whatsapp",
    )
    wa_addon = TargetInfo(
        target_key="addon:605cee21_whatsapp",
        kind="addon",
        identifier="605cee21_whatsapp",
        short_name="whatsapp",
        name="WhatsApp Add-on",
        version="2.4.0",
        repo_owner="FaserF",
        repo_name="hassio-addons",
        repo_url="https://github.com/FaserF/hassio-addons",
    )
    all_targets = {wa_int.target_key: wa_int, wa_addon.target_key: wa_addon}
    companions = find_companion_targets(wa_int, all_targets)
    assert len(companions) == 1
    assert companions[0].target_key == "addon:605cee21_whatsapp"

    sup = SimpleNamespace(
        addons=SimpleNamespace(
            logs=AsyncMock(
                return_value=(
                    "INFO: starting server\n"
                    "ERROR: Baileys Stream Errored (restartRequired) token=SecretToken999!\n"
                )
            )
        )
    )
    redactor = PrivacyRedactor({})
    redactor._harvested_literals.add("SecretToken999!")

    with (
        patch("custom_components.ha_sentinel.ecosystem.is_hassio", return_value=True),
        patch(
            "custom_components.ha_sentinel.ecosystem.get_supervisor_client",
            return_value=sup,
        ),
    ):
        ctx = await async_collect_ecosystem_context(hass, wa_int, all_targets, redactor)

    assert len(ctx["companions"]) == 1
    assert "Baileys Stream Errored" in ctx["log_excerpt"]
    assert "SecretToken999!" not in ctx["log_excerpt"]


def test_select_bug_template_prefers_addon_template_for_addons() -> None:
    """Multi-template repos (like ha-whatsapp) route add-ons to bug_report_addon.yml."""
    raw = [
        {
            "name": "bug_report.yml",
            "path": ".github/ISSUE_TEMPLATE/bug_report.yml",
            "content": "name: Integration Bug\nbody:\n  - type: textarea\n    attributes:\n      label: Bug\n",
        },
        {
            "name": "bug_report_addon.yml",
            "path": ".github/ISSUE_TEMPLATE/bug_report_addon.yml",
            "content": "name: Add-on Bug\nbody:\n  - type: textarea\n    attributes:\n      label: Add-on Bug\n",
        },
    ]
    sel_int = _select_bug_template(raw, target_kind="integration")
    sel_addon = _select_bug_template(raw, target_kind="addon")
    assert sel_int is not None and sel_int["path"].endswith("bug_report.yml")
    assert sel_addon is not None and sel_addon["path"].endswith("bug_report_addon.yml")

"""Automated error, crash, and redacted diagnostic reporting profile."""

from __future__ import annotations

from typing import Any

from ..const import (
    CONF_DRY_RUN,
    CONF_NOTIFY_ISSUE_CREATED,
    CONF_REQUIRE_APPROVAL,
    CONF_SKIP_OUTDATED,
)
from ..models import TargetInfo
from .base import ProfileMetadata, SentinelProfile

PROFILE_AUTOMATED_ERROR_REPORTING = "automated_error_reporting"


class AutomatedErrorReportingProfile(SentinelProfile):
    """Profile for automatic error/crash & diagnostic reporting on opted-in integrations."""

    metadata = ProfileMetadata(
        profile_id=PROFILE_AUTOMATED_ERROR_REPORTING,
        name="Automated Error & Diagnostic Reporting",
        description=(
            "Automatically submit deduplicated, privacy-redacted error reports and "
            "diagnostics for supported and opted-in integrations."
        ),
        capabilities=frozenset(
            {
                "issue_reporting",
                "diagnostic_reporting",
                "opt_in_repairs",
                "issue_notifications",
            }
        ),
        default_options={
            CONF_DRY_RUN: False,
            CONF_REQUIRE_APPROVAL: False,
            CONF_SKIP_OUTDATED: True,
            CONF_NOTIFY_ISSUE_CREATED: True,
        },
    )

    def applies_to_target(self, target: TargetInfo, config: dict[str, Any]) -> bool:
        """Apply when target is officially supported/opted in and has a mapped repo."""
        return bool(
            target.full_repo
            and target.enabled
            and (target.is_official or target.is_faserf or target.untested_confirmed)
        )

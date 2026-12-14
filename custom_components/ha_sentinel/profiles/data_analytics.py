"""Automated anonymous GitHub-based data analytics profile."""

from __future__ import annotations

from typing import Any

from ..const import CONF_ANALYTICS_COOLDOWN_DAYS, DEFAULT_ANALYTICS_COOLDOWN_DAYS
from ..models import TargetInfo
from .base import ProfileMetadata, SentinelProfile

PROFILE_AUTOMATED_DATA_ANALYTICS = "automated_data_analytics"


class AutomatedDataAnalyticsProfile(SentinelProfile):
    """Profile for anonymous, opt-in GitHub Discussions analytics reporting."""

    metadata = ProfileMetadata(
        profile_id=PROFILE_AUTOMATED_DATA_ANALYTICS,
        name="Automated Anonymous Data Analytics",
        description=(
            "Periodically submit anonymous usage counters (main entity count and opt-in "
            "flags) via GitHub Discussions for opted-in integrations."
        ),
        capabilities=frozenset({"analytics", "opt_in_repairs"}),
        default_options={
            CONF_ANALYTICS_COOLDOWN_DAYS: DEFAULT_ANALYTICS_COOLDOWN_DAYS,
        },
    )

    def applies_to_target(self, target: TargetInfo, config: dict[str, Any]) -> bool:
        """Apply to integrations supporting and opted into anonymous analytics."""
        return bool(
            target.full_repo and target.analytics_supported and target.analytics_enabled
        )

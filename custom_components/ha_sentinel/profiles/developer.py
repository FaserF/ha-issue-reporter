"""Developer profile for integration and HA App repository owners."""

from __future__ import annotations

from typing import Any

from ..const import (
    CONF_ALLOW_DEV_EDGE,
    CONF_DRY_RUN,
    CONF_OWNER_FILTER_MODE,
    CONF_SKIP_OUTDATED,
    OWNER_FILTER_SELF,
)
from ..models import TargetInfo
from .base import ProfileMetadata, SentinelProfile

PROFILE_DEVELOPER = "developer"


class DeveloperProfile(SentinelProfile):
    """Profile tailored for Home Assistant integration and add-on developers."""

    metadata = ProfileMetadata(
        profile_id=PROFILE_DEVELOPER,
        name="Developer (Integration & App Owner)",
        description=(
            "Monitor your own repositories, dev/edge pre-releases, and private repos "
            "with optional dry-run or approval workflows."
        ),
        capabilities=frozenset(
            {
                "issue_reporting",
                "diagnostic_reporting",
                "developer_tools",
                "private_repos",
                "dev_edge_tracking",
            }
        ),
        default_options={
            CONF_OWNER_FILTER_MODE: OWNER_FILTER_SELF,
            CONF_ALLOW_DEV_EDGE: True,
            CONF_SKIP_OUTDATED: True,
            CONF_DRY_RUN: False,
        },
    )

    def applies_to_target(self, target: TargetInfo, config: dict[str, Any]) -> bool:
        """Apply to owner-matched targets or explicitly enabled targets."""
        return bool(target.full_repo and (target.owner_matched or target.enabled))

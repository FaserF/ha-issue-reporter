"""Base interface for extensible HA Sentinel operational profiles."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

from ..models import TargetInfo


@dataclass(frozen=True, kw_only=True)
class ProfileMetadata:
    """Declarative metadata describing an HA Sentinel profile."""

    profile_id: str
    name: str
    description: str
    capabilities: frozenset[str] = field(default_factory=frozenset)
    default_options: dict[str, Any] = field(default_factory=dict)


class SentinelProfile(ABC):
    """Abstract base class for pluggable HA Sentinel profiles."""

    metadata: ProfileMetadata

    @property
    def profile_id(self) -> str:
        """Return unique profile identifier."""
        return self.metadata.profile_id

    @property
    def capabilities(self) -> frozenset[str]:
        """Return capability flags enabled by this profile."""
        return self.metadata.capabilities

    @abstractmethod
    def applies_to_target(self, target: TargetInfo, config: dict[str, Any]) -> bool:
        """Return True if this profile activates handling for the given target."""

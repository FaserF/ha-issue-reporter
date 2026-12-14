"""Extensible profile registry and conflict-free profile combiner."""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from .base import SentinelProfile


class ProfileRegistry:
    """Registry allowing modular, combinable HA Sentinel operational profiles."""

    def __init__(self) -> None:
        """Initialize an empty profile registry."""
        self._profiles: dict[str, SentinelProfile] = {}

    def register(self, profile: SentinelProfile) -> None:
        """Register a profile instance by its unique profile_id."""
        self._profiles[profile.profile_id] = profile

    def get(self, profile_id: str) -> SentinelProfile | None:
        """Return registered profile or None."""
        return self._profiles.get(profile_id)

    def list_profiles(self) -> list[SentinelProfile]:
        """Return all registered profiles in registration order."""
        return list(self._profiles.values())

    def profile_ids(self) -> tuple[str, ...]:
        """Return all registered profile IDs."""
        return tuple(self._profiles.keys())

    def resolve_profiles(
        self, active_ids: Iterable[str] | None
    ) -> list[SentinelProfile]:
        """Resolve, validate, and deduplicate active profiles preserving order."""
        if not active_ids:
            return []
        seen: set[str] = set()
        resolved: list[SentinelProfile] = []
        for raw_id in active_ids:
            pid = str(raw_id).strip()
            if pid and pid not in seen and pid in self._profiles:
                seen.add(pid)
                resolved.append(self._profiles[pid])
        return resolved

    def combined_capabilities(self, active_ids: Iterable[str] | None) -> frozenset[str]:
        """Compute union of capabilities across all active profiles without redundancy."""
        caps: set[str] = set()
        for profile in self.resolve_profiles(active_ids):
            caps.update(profile.capabilities)
        return frozenset(caps)

    def has_capability(self, active_ids: Iterable[str] | None, capability: str) -> bool:
        """Return True if any active profile grants the requested capability."""
        return capability in self.combined_capabilities(active_ids)

    def merge_default_options(
        self,
        active_ids: Iterable[str] | None,
        explicit_options: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Merge profile defaults cleanly, with explicit user options taking precedence."""
        merged: dict[str, Any] = {}
        for profile in self.resolve_profiles(active_ids):
            for key, value in profile.metadata.default_options.items():
                merged.setdefault(key, value)
        if explicit_options:
            merged.update(explicit_options)
        return merged

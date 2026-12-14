"""Deterministic, persistent, user-friendly instance identifier for HA Sentinel."""

from __future__ import annotations

import hashlib

from homeassistant.core import HomeAssistant
from homeassistant.helpers import instance_id as ha_instance_id
from homeassistant.util.hass_dict import HassKey

from .const import DOMAIN

_DATA_INSTANCE_ID: HassKey[str] = HassKey(f"{DOMAIN}_instance_id")


def derive_sentinel_instance_id(core_instance_uuid: str) -> str:
    """Derive a deterministic, user-friendly, privacy-safe instance ID.

    Format: ``ha-xxxx-xxxx`` (e.g. ``ha-4f9a-c21e``), derived via SHA-256 from
    Home Assistant's persistent core instance UUID so it remains identical across
    HA Sentinel uninstalls/reinstalls without exposing the raw HA UUID.
    """
    cleaned = core_instance_uuid.strip()
    digest = hashlib.sha256(f"ha-sentinel:{cleaned}".encode()).hexdigest()
    return f"ha-{digest[:4]}-{digest[4:8]}"


async def async_get_sentinel_instance_id(hass: HomeAssistant) -> str:
    """Return the persistent HA Sentinel instance ID for this Home Assistant instance."""
    cached = hass.data.get(_DATA_INSTANCE_ID)
    if cached:
        return cached
    core_uuid = await ha_instance_id.async_get(hass)
    sentinel_id = derive_sentinel_instance_id(str(core_uuid))
    hass.data[_DATA_INSTANCE_ID] = sentinel_id
    return sentinel_id

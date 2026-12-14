# Universal HA Sentinel Integration Discovery Standard (HA 2026.12+)

Any Home Assistant custom integration can natively integrate with **HA Sentinel** using Home Assistant's built-in `SOURCE_INTEGRATION_DISCOVERY` flow—with **zero hardcoded repository lists**, **zero runtime dependency on `ha_sentinel`**, and a **100% safe no-op** if the user does not have HA Sentinel installed.

## How It Works

1. When your integration sets up its config entry (`async_setup_entry`), call `async_notify_ha_sentinel(hass, entry)` once in the background.
2. The helper dynamically reads your integration's own `domain`, `name`, `version`, and GitHub repository URL directly from Home Assistant's loaded `manifest.json`.
3. It checks whether `ha_sentinel` is installed/loaded; if not, it exits cleanly with zero overhead and zero warnings.
4. If `ha_sentinel` is available, it dispatches `hass.config_entries.flow.async_init("ha_sentinel", context={"source": SOURCE_INTEGRATION_DISCOVERY}, data={...})`, prompting the user via HA Sentinel's opt-in flow.
5. Optionally, your integration can register a lightweight anonymous analytics counter hook returning only safe primitive counts (never secrets, hosts, or PII).

## Reusable Drop-In Helper (`ha_sentinel_discovery.py`)

Drop this self-contained module into `custom_components/<your_domain>/ha_sentinel_discovery.py`:

```python
"""Optional HA Sentinel discovery and anonymous analytics hook (HA 2026.12+)."""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import Any

from homeassistant.config_entries import SOURCE_INTEGRATION_DISCOVERY, ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.loader import async_get_integration

_LOGGER = logging.getLogger(__name__)
_SENTINEL_DOMAIN = "ha_sentinel"
_NOTIFIED_KEY = "_ha_sentinel_notified_domains"


async def async_register_with_ha_sentinel(
    hass: HomeAssistant,
    entry: ConfigEntry,
    *,
    supports_analytics: bool = True,
    analytics_callback: Callable[[HomeAssistant, list[ConfigEntry]], dict[str, Any]]
    | None = None,
) -> None:
    """Trigger HA Sentinel discovery once per domain; safe no-op if unavailable."""
    domain = entry.domain
    notified: set[str] = hass.data.setdefault(_NOTIFIED_KEY, set())
    if domain in notified:
        return
    notified.add(domain)

    # Register optional anonymous analytics counters if HA Sentinel is loaded
    if analytics_callback is not None:
        providers = hass.data.setdefault(f"{_SENTINEL_DOMAIN}_analytics_providers", {})
        if isinstance(providers, dict):
            providers[domain] = analytics_callback

    # Safe no-op if ha_sentinel is not installed
    try:
        await async_get_integration(hass, _SENTINEL_DOMAIN)
    except Exception:
        return

    try:
        integration = await async_get_integration(hass, domain)
        manifest = integration.manifest
        repo_url = str(
            manifest.get("issue_tracker") or manifest.get("documentation") or ""
        )
        await hass.config_entries.flow.async_init(
            _SENTINEL_DOMAIN,
            context={"source": SOURCE_INTEGRATION_DISCOVERY},
            data={
                "domain": domain,
                "name": str(manifest.get("name") or domain),
                "version": str(manifest.get("version") or "0.0.0"),
                "repository": repo_url,
                "supports_analytics": supports_analytics,
            },
        )
    except Exception as err:
        _LOGGER.debug("Optional HA Sentinel discovery skipped for %s: %s", domain, err)
```

## Wiring in `__init__.py`

Call the helper inside `async_setup_entry` using `entry.async_create_background_task`:

```python
from .ha_sentinel_discovery import async_register_with_ha_sentinel

# Inside async_setup_entry(hass, entry):
entry.async_create_background_task(
    hass,
    async_register_with_ha_sentinel(hass, entry),
    f"{entry.domain}_ha_sentinel_discovery",
)
```

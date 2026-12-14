"""Frontend bootstrap for Issue Reporter (panel + dashboard bundle)."""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING

from homeassistant.core import callback

from ..const import DOMAIN
from .dashboard_bundle import async_setup_dashboard_bundle
from .panel import async_setup_panel
from .static_files import async_setup_static_files

if TYPE_CHECKING:
    from homeassistant.core import CALLBACK_TYPE, HomeAssistant

DATA_FE_LOCK = f"{DOMAIN}_fe_lock"


async def async_setup_frontend(
    hass: HomeAssistant, *, show_in_sidebar: bool = True
) -> CALLBACK_TYPE:
    """Serve static files, register panel and dashboard bundle."""
    lock = hass.data.setdefault(DATA_FE_LOCK, asyncio.Lock())
    async with lock:
        await async_setup_static_files(hass)
        if "frontend" not in hass.config.components:

            @callback
            def _noop() -> None:
                return None

            return _noop

        remove_panel = await async_setup_panel(hass, show_in_sidebar=show_in_sidebar)
        remove_bundle = await async_setup_dashboard_bundle(hass)

    @callback
    def _async_unload() -> None:
        remove_bundle()
        remove_panel()

    return _async_unload

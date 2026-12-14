"""Runtime-guarded admin LLM API for Issue Reporter (HA 2026.11+)."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import voluptuous as vol
from homeassistant.helpers import llm

from .const import DOMAIN

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry
    from homeassistant.core import CALLBACK_TYPE, HomeAssistant

TOOLS_SUPPORTED = hasattr(llm, "ToolResult") and hasattr(llm, "LLM_API_HOME_ASSISTANT")


async def async_setup_llm_api(
    hass: HomeAssistant, entry: ConfigEntry
) -> CALLBACK_TYPE | None:
    """Register admin-only Issue Reporter LLM API when HA supports it."""
    if not TOOLS_SUPPORTED:
        return None

    class _GetFindingsTool(llm.Tool):
        name = "issue_reporter_get_findings"
        description = "List pending Issue Reporter drafts and current scan stats."
        parameters: Any = vol.Schema({})

        async def async_call(
            self,
            hass: HomeAssistant,
            tool_input: llm.ToolInput,
            llm_context: llm.LLMContext,
        ) -> Any:
            coord = getattr(entry, "runtime_data", None)
            if coord is None:
                return {"error": "not_ready"}
            return {
                "pending_count": len(coord.pending_drafts),
                "drafts": [
                    {
                        "draft_id": k,
                        "repo": d.repo,
                        "title": d.title,
                        "occurrences": d.occurrences,
                    }
                    for k, d in coord.pending_drafts.items()
                ],
            }

    class _DismissDraftTool(llm.Tool):
        name = "issue_reporter_dismiss_draft"
        description = "Dismiss a pending Issue Reporter draft by draft_id."
        parameters: Any = vol.Schema({vol.Required("draft_id"): str})

        async def async_call(
            self,
            hass: HomeAssistant,
            tool_input: llm.ToolInput,
            llm_context: llm.LLMContext,
        ) -> Any:
            coord = getattr(entry, "runtime_data", None)
            if coord is None:
                return {"error": "not_ready"}
            await coord.async_dismiss_draft(tool_input.tool_args["draft_id"])
            return {"dismissed": tool_input.tool_args["draft_id"]}

    class _IssueReporterAPI(llm.API):
        requires_admin = True

        async def async_get_api_instance(
            self, llm_context: llm.LLMContext
        ) -> llm.APIInstance:
            return llm.APIInstance(
                api=self,
                api_prompt="Admin tools to inspect and triage Home Assistant log findings in Issue Reporter.",
                llm_context=llm_context,
                tools=[_GetFindingsTool(), _DismissDraftTool()],
            )

    return llm.async_register_api(
        hass,
        _IssueReporterAPI(hass=hass, id=DOMAIN, name="Issue Reporter"),
    )

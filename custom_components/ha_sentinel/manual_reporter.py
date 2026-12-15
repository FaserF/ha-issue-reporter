"""Manual GitHub Issue Reporter for HA Sentinel Web UI Panel."""

from __future__ import annotations

import importlib
import json
import platform
from typing import TYPE_CHECKING, Any

import yaml
from homeassistant.const import __version__ as HA_VERSION
from homeassistant.core import HomeAssistant
from homeassistant.helpers.system_info import async_get_system_info

from .auth import GitHubAuthError
from .const import CONF_DRY_RUN, LOGGER, TARGET_ADDON, TARGET_INTEGRATION
from .dedup import is_dev_or_edge
from .ecosystem import build_ecosystem_pairs
from .github_types import (
    GitHubAPIError,
    GitHubNetworkError,
    GitHubRateLimitError,
)
from .ha_context import collect_ha_target_context
from .models import TargetInfo
from .template_engine import _infer_install_type, _match_dropdown_option

if TYPE_CHECKING:
    from .coordinator import HaSentinelCoordinator

_MAX_DIAG_CHARS = 6000
_MAX_LOGS_CHARS = 6000


def _build_manual_context(
    sys_info: dict[str, Any],
    ha_ctx: dict[str, Any],
    target: TargetInfo,
) -> dict[str, Any]:
    """Build prefill context for manual YAML Issue Forms."""
    return {
        "ha_version": HA_VERSION,
        "ha_install_type": _infer_install_type(sys_info),
        "python_version": platform.python_version(),
        "target_name": target.name,
        "target_short_name": target.short_name,
        "target_kind": target.kind,
        "target_version": target.version,
        "target_channel": target.channel,
        "is_prerelease": is_dev_or_edge(target),
        "device_model": ha_ctx.get("device_model", ""),
        "app_sw_version": ha_ctx.get("app_sw_version", ""),
        "variant": ha_ctx.get("variant", ""),
        "connection_method": ha_ctx.get("connection_method", ""),
        "plan": ha_ctx.get("plan", ""),
        "related_addon_version": ha_ctx.get("related_addon_version", ""),
        "departure_type": ha_ctx.get("departure_type", ""),
        "num_departures": ha_ctx.get("num_departures", ""),
        "api_endpoint": ha_ctx.get("api_endpoint", ""),
    }


def _prefill_input(fid: str, label_low: str, ctx: dict[str, Any], default: str) -> str:
    """Return a clean prefill string for a manual input field (empty if unknown)."""
    if default:
        return default
    is_ha_ver = (
        (
            fid in ("ha_version", "core_version", "homeassistant_version")
            or "home assistant" in label_low
        )
        and "integration" not in label_low
        and "app" not in label_low
    )
    if fid in ("env_version", "environment"):
        return (
            f"Home Assistant {ctx['ha_version']} "
            f"({ctx['ha_install_type']}, Python {ctx['python_version']})"
        )
    if is_ha_ver:
        return str(ctx["ha_version"])
    if fid == "addon_version" and ctx["target_kind"] != TARGET_ADDON:
        return str(ctx["related_addon_version"])
    is_target_ver = (
        fid
        in (
            "version",
            "integration_version",
            "version_integration",
            "addon_version",
            "component_version",
            "app_version",
        )
        or label_low in ("version", "version / release")
        or any(
            phrase in label_low
            for phrase in (
                "integration version",
                "app version",
                "add-on version",
                "component version",
                "version of the app",
                "version of this repository",
            )
        )
    )
    if is_target_ver:
        return str(ctx["target_version"])
    if any(
        k in fid or k in label_low
        for k in ("valetudo_version", "openwrt_version", "firmware_version")
    ) or ("version" in fid and ctx["app_sw_version"]):
        return str(ctx["app_sw_version"])
    if any(
        k in fid or k in label_low
        for k in ("robot_model", "router_model", "device_model", "model / brand")
    ):
        return str(ctx["device_model"])
    if "variant" in fid or "variant" in label_low:
        return str(ctx["variant"])
    if any(
        k in fid or k in label_low for k in ("connection", "setup_type", "setup type")
    ):
        return str(ctx["connection_method"])
    if any(k in fid or k in label_low for k in ("plan", "tier")):
        return str(ctx["plan"])
    if "departure_type" in fid or "departure type" in label_low:
        return str(ctx["departure_type"])
    if "num_departures" in fid or "number of departures" in label_low:
        return str(ctx["num_departures"])
    if "api_endpoint" in fid or "api endpoint" in label_low:
        return str(ctx["api_endpoint"])
    return ""


def _prefill_dropdown(
    fid: str, label_low: str, options: list[str], ctx: dict[str, Any]
) -> str:
    """Return best matching dropdown option for manual form prefill."""
    if not options:
        return ""
    if any(k in fid or k in label_low for k in ("install", "installation")):
        return _match_dropdown_option(options, [ctx["ha_install_type"]])
    if any(k in fid or k in label_low for k in ("app", "addon", "add-on", "component")):
        return _match_dropdown_option(
            options, [ctx["target_short_name"], ctx["target_name"]]
        )
    if any(
        k in fid or k in label_low for k in ("connection", "setup_type", "setup type")
    ):
        cands = [ctx["connection_method"]] if ctx["connection_method"] else []
        return (
            _match_dropdown_option(options, [*cands, "Other"]) if cands else options[0]
        )
    if "variant" in fid or "variant" in label_low:
        cands = [ctx["variant"]] if ctx["variant"] else []
        return (
            _match_dropdown_option(options, [*cands, "Other"]) if cands else options[0]
        )
    if any(k in fid or k in label_low for k in ("plan", "tier")):
        cands = [ctx["plan"]] if ctx["plan"] else []
        return (
            _match_dropdown_option(options, [*cands, "Other"]) if cands else options[0]
        )
    return options[0]


def _normalize_form_fields(
    body: list[Any], ctx: dict[str, Any]
) -> list[dict[str, Any]]:
    """Normalize YAML Issue Form body items into UI-renderable field descriptors."""
    fields: list[dict[str, Any]] = []
    for idx, item in enumerate(body):
        if not isinstance(item, dict):
            continue
        ftype = str(item.get("type") or "").strip().lower()
        if ftype not in ("markdown", "input", "textarea", "dropdown", "checkboxes"):
            continue
        fid = str(item.get("id") or f"field_{idx}").strip()
        attrs = (
            item.get("attributes") if isinstance(item.get("attributes"), dict) else {}
        )
        validations = (
            item.get("validations") if isinstance(item.get("validations"), dict) else {}
        )
        label = str(attrs.get("label") or fid).strip()
        label_low = label.lower()
        fid_low = fid.lower()
        required = bool(validations.get("required", False))

        field: dict[str, Any] = {
            "id": fid,
            "type": ftype,
            "label": label,
            "description": str(attrs.get("description") or ""),
            "placeholder": str(attrs.get("placeholder") or ""),
            "required": required,
            "render": str(attrs.get("render") or ""),
        }

        if ftype == "markdown":
            field["value"] = str(attrs.get("value") or "")
        elif ftype == "input":
            default = str(attrs.get("value") or "")
            field["value"] = _prefill_input(fid_low, label_low, ctx, default)
        elif ftype == "textarea":
            field["value"] = str(attrs.get("value") or "")
        elif ftype == "dropdown":
            opts = [str(o) for o in (attrs.get("options") or [])]
            field["options"] = opts
            field["value"] = _prefill_dropdown(fid_low, label_low, opts, ctx)
        elif ftype == "checkboxes":
            raw_opts = attrs.get("options") or []
            norm_opts: list[dict[str, Any]] = []
            checked_list: list[bool] = []
            for opt in raw_opts:
                if isinstance(opt, dict):
                    opt_lbl = str(opt.get("label") or "").strip()
                    opt_req = bool(opt.get("required", False))
                else:
                    opt_lbl = str(opt).strip()
                    opt_req = False
                opt_low = opt_lbl.lower()
                is_checked = any(
                    k in opt_low
                    for k in ("beta", "pre-release", "prerelease", "dev", "edge")
                ) and bool(ctx["is_prerelease"])
                norm_opts.append({"label": opt_lbl, "required": opt_req})
                checked_list.append(is_checked)
            field["options"] = norm_opts
            field["value"] = checked_list

        fields.append(field)
    return fields


async def async_get_target_forms(
    hass: HomeAssistant,
    coord: HaSentinelCoordinator,
    target_key: str,
) -> dict[str, Any]:
    """Fetch and parse modern YAML Issue Forms for a target repository."""
    target = coord.targets.get(target_key)
    if target is None or not target.repo_owner or not target.repo_name:
        raise ValueError(f"Unknown or non-GitHub target: {target_key}")

    sys_info = await async_get_system_info(hass)
    ha_ctx = collect_ha_target_context(hass, target)
    ctx = _build_manual_context(sys_info, ha_ctx, target)

    raw_forms = await coord.github.async_fetch_issue_forms(
        target.repo_owner, target.repo_name
    )
    parsed_forms: list[dict[str, Any]] = []
    for raw in raw_forms:
        try:
            data = yaml.safe_load(raw["content"])
        except yaml.YAMLError as err:
            LOGGER.debug("Skipping invalid YAML form %s: %s", raw["path"], err)
            continue
        if not isinstance(data, dict) or not isinstance(data.get("body"), list):
            continue
        raw_labels = data.get("labels")
        labels = (
            [str(lbl) for lbl in raw_labels if str(lbl).strip()]
            if isinstance(raw_labels, list)
            else []
        )
        parsed_forms.append(
            {
                "path": raw["path"],
                "name": str(data.get("name") or raw["name"]),
                "description": str(data.get("description") or ""),
                "title": str(data.get("title") or ""),
                "labels": labels,
                "fields": _normalize_form_fields(data["body"], ctx),
            }
        )

    return {
        "target": {
            "target_key": target.target_key,
            "name": target.name,
            "short_name": target.short_name,
            "domain": target.identifier,
            "kind": target.kind,
            "repo": target.full_repo,
            "version": target.version,
            "channel": target.channel,
        },
        "has_modern_forms": bool(parsed_forms),
        "forms": parsed_forms,
    }


def _import_diagnostics_module(domain: str) -> Any | None:
    """Import an integration's diagnostics module if present."""
    for prefix in (
        f"custom_components.{domain}.diagnostics",
        f"homeassistant.components.{domain}.diagnostics",
    ):
        try:
            return importlib.import_module(prefix)
        except ImportError:
            continue
    return None


async def async_collect_target_diagnostics(
    hass: HomeAssistant,
    coord: HaSentinelCoordinator,
    target: TargetInfo,
) -> str:
    """Collect and redact integration diagnostics JSON and recent logs for target."""
    parts: list[str] = []

    if target.kind == TARGET_INTEGRATION and target.identifier:
        entries = hass.config_entries.async_entries(target.identifier)
        if entries:
            diag_mod = await hass.async_add_executor_job(
                _import_diagnostics_module, target.identifier
            )
            diag_fn = getattr(diag_mod, "async_get_config_entry_diagnostics", None)
            if callable(diag_fn):
                entry_diags: list[Any] = []
                for entry in entries[:2]:
                    try:
                        data = await diag_fn(hass, entry)
                        entry_diags.append({"entry_title": entry.title, "data": data})
                    except Exception as err:
                        LOGGER.debug(
                            "Diagnostics collection failed for %s: %s",
                            target.identifier,
                            err,
                        )
                if entry_diags:
                    raw_json = json.dumps(entry_diags, default=str, indent=2)
                    redacted_json = coord.redactor.redact(raw_json).text
                    if len(redacted_json) > _MAX_DIAG_CHARS:
                        redacted_json = (
                            f"{redacted_json[:_MAX_DIAG_CHARS]}\n... (truncated)"
                        )
                    parts.append(
                        f"**Integration Diagnostics (`{target.identifier}`)**\n\n"
                        f"```json\n{redacted_json}\n```"
                    )

    recent_logs = coord.get_recent_logs(target.target_key)
    if recent_logs:
        raw_logs = "\n".join(recent_logs[-30:])
        redacted_logs = coord.redactor.redact(raw_logs).text
        if len(redacted_logs) > _MAX_LOGS_CHARS:
            redacted_logs = f"... (truncated)\n{redacted_logs[-_MAX_LOGS_CHARS:]}"
        parts.append(
            f"**Recent Logs (`{target.short_name}`)**\n\n```text\n{redacted_logs}\n```"
        )

    if not parts:
        return (
            "<details>\n<summary>Diagnostics & Recent Logs</summary>\n\n"
            "_No integration diagnostics or recent error logs available for this target._\n"
            "</details>"
        )

    joined = "\n\n".join(parts)
    return (
        "<details>\n<summary>Diagnostics & Recent Logs</summary>\n\n"
        f"{joined}\n\n</details>"
    )


async def _build_environment_section(
    hass: HomeAssistant,
    coord: HaSentinelCoordinator,
    target: TargetInfo,
) -> str:
    """Build non-sensitive environment summary Markdown section."""
    sys_info = await async_get_system_info(hass)
    install_type = _infer_install_type(sys_info)
    lines = [
        "### Environment",
        "",
        f"- **Home Assistant Core:** `{HA_VERSION}` ({install_type})",
        f"- **Python:** `{platform.python_version()}`",
        f"- **OS / Architecture:** `{platform.system()} {platform.machine()}`",
        f"- **{target.name}:** `{target.version}` (channel: `{target.channel}`)",
    ]
    for pair in build_ecosystem_pairs(coord.targets):
        if pair["integration"] == target.target_key:
            companions = ", ".join(
                f"{c['name']} (`{c['version']}`)" for c in pair["companions"]
            )
            if companions:
                lines.append(f"- **Related Services:** {companions}")
    return "\n".join(lines)


async def async_build_manual_preview(
    hass: HomeAssistant,
    coord: HaSentinelCoordinator,
    payload: dict[str, Any],
) -> dict[str, Any]:
    """Render, redact, and leak-check a manual issue report preview."""
    target_key = str(payload["target_key"])
    target = coord.targets.get(target_key)
    if (
        target is None
        or not target.repo_owner
        or not target.repo_name
        or not target.full_repo
    ):
        raise ValueError(f"Unknown or non-GitHub target: {target_key}")

    raw_title = str(payload.get("title") or "").strip()
    if not raw_title:
        raise ValueError("Issue title is required")

    sections: list[str] = []
    values = payload.get("values") or {}
    form_fields = payload.get("fields") or []
    labels = [str(lbl) for lbl in (payload.get("labels") or []) if str(lbl).strip()]

    if isinstance(form_fields, list) and form_fields:
        for field in form_fields:
            if not isinstance(field, dict):
                continue
            ftype = str(field.get("type") or "")
            if ftype == "markdown":
                continue
            fid = str(field.get("id") or "")
            label = str(field.get("label") or fid).strip()
            val = values.get(fid)
            if ftype == "checkboxes" and isinstance(field.get("options"), list):
                checked_flags = val if isinstance(val, list) else []
                cb_lines: list[str] = []
                for idx, opt in enumerate(field["options"]):
                    opt_lbl = (
                        str(opt.get("label") or "")
                        if isinstance(opt, dict)
                        else str(opt)
                    )
                    is_checked = (
                        bool(checked_flags[idx]) if idx < len(checked_flags) else False
                    )
                    cb_lines.append(f"- [{'x' if is_checked else ' '}] {opt_lbl}")
                rendered_val = "\n".join(cb_lines)
            else:
                rendered_val = str(val or "").strip() or "_No response_"
                render_lang = str(field.get("render") or "").strip()
                if (
                    ftype == "textarea"
                    and render_lang
                    and not rendered_val.startswith("```")
                ):
                    rendered_val = f"```{render_lang}\n{rendered_val}\n```"
            sections.append(f"### {label}\n\n{rendered_val}")
    else:
        desc = str(values.get("description") or "").strip()
        if not desc:
            raise ValueError("Issue description is required")
        sections.append(f"### Description\n\n{desc}")

    if payload.get("include_diagnostics"):
        diag_block = await async_collect_target_diagnostics(hass, coord, target)
        if diag_block:
            sections.append(diag_block)

    if payload.get("include_environment"):
        sections.append(await _build_environment_section(hass, coord, target))

    sections.append(
        "---\n"
        "*Submitted via [HA Sentinel](https://github.com/FaserF/ha-sentinel) "
        "Manual Issue Reporter.*"
    )

    raw_body = "\n\n".join(sections)
    red_title = coord.redactor.redact(raw_title)
    red_body = coord.redactor.redact(raw_body)
    safe, reasons = coord.redactor.verify_no_leaks(red_title.text, red_body.text)

    similar_issues: list[dict[str, Any]] = []
    try:
        query_terms = " ".join(red_title.text.split()[:6])
        if query_terms:
            items = await coord.github.async_search_issues(
                target.repo_owner, target.repo_name, query_terms, per_page=3
            )
            similar_issues = [
                {
                    "number": it.get("number"),
                    "title": it.get("title", ""),
                    "url": it.get("html_url", ""),
                    "state": it.get("state", "open"),
                }
                for it in items
                if isinstance(it, dict) and it.get("html_url")
            ]
    except (
        GitHubAPIError,
        GitHubAuthError,
        GitHubNetworkError,
        GitHubRateLimitError,
    ) as err:
        LOGGER.debug("Similar issues search skipped for %s: %s", target.full_repo, err)

    return {
        "repo": target.full_repo,
        "title": red_title.text[:120],
        "body": red_body.text,
        "labels": labels,
        "replacements_count": red_title.replacements_count
        + red_body.replacements_count,
        "leak_guard_passed": safe,
        "leak_guard_reasons": reasons,
        "similar_issues": similar_issues,
    }


async def async_submit_manual_issue(
    hass: HomeAssistant,
    coord: HaSentinelCoordinator,
    payload: dict[str, Any],
) -> dict[str, Any]:
    """Submit a manually composed issue directly to GitHub."""
    opts = {**coord.entry.data, **coord.entry.options}
    if bool(opts.get(CONF_DRY_RUN, False)):
        raise ValueError("Dry-run mode is enabled; disable dry-run to submit to GitHub")

    preview = await async_build_manual_preview(hass, coord, payload)
    if not preview["leak_guard_passed"]:
        reasons = ", ".join(preview["leak_guard_reasons"])
        raise ValueError(f"Blocked by Leak Guard: {reasons}")

    target = coord.targets[str(payload["target_key"])]
    assert target.repo_owner and target.repo_name
    result = await coord.github.async_create_issue(
        target.repo_owner,
        target.repo_name,
        preview["title"],
        preview["body"],
        labels=preview["labels"] or None,
        account_id=target.account_id,
    )
    coord.stats.issues_created += 1
    coord.stats.last_issue_url = str(result.get("html_url") or "")
    return {
        "ok": True,
        "issue_number": result.get("number"),
        "issue_url": str(result.get("html_url") or ""),
        "title": preview["title"],
    }

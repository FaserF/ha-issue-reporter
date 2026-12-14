#!/usr/bin/env python3
"""Universal, zero-hardcoding generator for HA Sentinel discovery + analytics PR patches."""

from __future__ import annotations

import argparse
import ast
import json
import sys
from pathlib import Path

DISCOVERY_HELPER_TEMPLATE = '''"""Optional HA Sentinel discovery and anonymous analytics hook (HA 2026.12+)."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.config_entries import SOURCE_INTEGRATION_DISCOVERY, ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.loader import async_get_integration

_LOGGER = logging.getLogger(__name__)
_SENTINEL_DOMAIN = "ha_sentinel"
_NOTIFIED_KEY = "_ha_sentinel_notified_domains"


def _collect_anonymous_counters(
    _hass: HomeAssistant, entries: list[ConfigEntry]
) -> dict[str, Any]:
    """Return strictly anonymous integration-level counters (zero secrets/PII)."""
    return {
        "configured_entries": len(entries),
    }


async def async_register_with_ha_sentinel(
    hass: HomeAssistant,
    entry: ConfigEntry,
) -> None:
    """Trigger HA Sentinel discovery once per domain; safe no-op if unavailable."""
    domain = entry.domain
    notified: set[str] = hass.data.setdefault(_NOTIFIED_KEY, set())
    if domain in notified:
        return
    notified.add(domain)

    providers = hass.data.setdefault(f"{_SENTINEL_DOMAIN}_analytics_providers", {})
    if isinstance(providers, dict):
        providers[domain] = _collect_anonymous_counters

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
                "supports_analytics": True,
            },
        )
    except Exception as err:
        _LOGGER.debug("Optional HA Sentinel discovery skipped for %s: %s", domain, err)
'''


def inject_into_target_repo(repo_dir: Path) -> dict[str, str]:
    """Dynamically locate custom_components/<domain> and wire HA Sentinel discovery cleanly."""
    cc_dir = repo_dir / "custom_components"
    if not cc_dir.is_dir():
        raise FileNotFoundError(f"No custom_components/ directory in {repo_dir}")

    manifests = sorted(cc_dir.glob("*/manifest.json"))
    if not manifests:
        raise FileNotFoundError(f"No manifest.json found under {cc_dir}")

    manifest_path = manifests[0]
    comp_dir = manifest_path.parent
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    domain = str(manifest.get("domain") or comp_dir.name)
    name = str(manifest.get("name") or domain)

    helper_path = comp_dir / "ha_sentinel_discovery.py"
    helper_path.write_text(DISCOVERY_HELPER_TEMPLATE, encoding="utf-8")

    init_path = comp_dir / "__init__.py"
    if not init_path.is_file():
        raise FileNotFoundError(f"Missing {init_path}")

    source = init_path.read_text(encoding="utf-8")
    if "async_register_with_ha_sentinel" in source:
        return {
            "domain": domain,
            "name": name,
            "helper": str(helper_path.relative_to(repo_dir)),
            "init_modified": "already_present",
        }

    tree = ast.parse(source)
    setup_fn: ast.AsyncFunctionDef | None = None
    for node in tree.body:
        if isinstance(node, ast.AsyncFunctionDef) and node.name == "async_setup_entry":
            setup_fn = node
            break

    if setup_fn is None:
        raise ValueError(f"Could not find async_setup_entry in {init_path}")

    # Determine parameter names dynamically (usually hass, entry)
    args = [a.arg for a in setup_fn.args.args]
    hass_arg = args[0] if len(args) >= 1 else "hass"
    entry_arg = args[1] if len(args) >= 2 else "entry"

    # Find the final `return True` statement inside async_setup_entry
    return_stmt: ast.Return | None = None
    for stmt in reversed(setup_fn.body):
        if isinstance(stmt, ast.Return):
            return_stmt = stmt
            break

    lines = source.splitlines(keepends=True)
    # 1. Insert import right after the last top-level import statement
    last_import_end = 0
    for node in tree.body:
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            last_import_end = max(
                last_import_end, getattr(node, "end_lineno", node.lineno)
            )

    import_line = "from .ha_sentinel_discovery import async_register_with_ha_sentinel\n"
    insert_import_idx = last_import_end
    lines.insert(insert_import_idx, import_line)

    # Adjust target line index (+1 because we inserted import_line above it)
    if return_stmt is not None:
        target_idx = return_stmt.lineno - 1 + 1
        indent = " " * return_stmt.col_offset
    else:
        target_idx = (setup_fn.end_lineno or setup_fn.lineno) + 1
        indent = " " * (setup_fn.col_offset + 4)

    hook_lines = [
        f"{indent}{entry_arg}.async_create_background_task(\n",
        f"{indent}    {hass_arg},\n",
        f"{indent}    async_register_with_ha_sentinel({hass_arg}, {entry_arg}),\n",
        f'{indent}    f"{{{entry_arg}.domain}}_ha_sentinel_discovery",\n',
        f"{indent})\n",
    ]
    lines[target_idx:target_idx] = hook_lines
    updated_source = "".join(lines)

    # Verify syntax via AST before writing
    ast.parse(updated_source)
    init_path.write_text(updated_source, encoding="utf-8")

    return {
        "domain": domain,
        "name": name,
        "helper": str(helper_path.relative_to(repo_dir)),
        "init_modified": str(init_path.relative_to(repo_dir)),
    }


def main() -> int:
    """CLI entrypoint for analytics-cross-repo-pr.yml."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo-dir", required=True, type=Path)
    args = parser.parse_args()
    result = inject_into_target_repo(args.repo_dir)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())

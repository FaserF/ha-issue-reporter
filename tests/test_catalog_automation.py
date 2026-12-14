"""Unit tests for HA Sentinel catalog intake, validation, and discovery PR generator."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from unittest.mock import patch

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT / "script") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "script"))

import catalog_intake_helper as intake  # noqa: E402
import render_discovery_pr as renderer  # noqa: E402

SAMPLE_ADD_BODY = """### Component Type

integration

### GitHub Repository

FaserF/ha-demo

### Repository Visibility

public

### Opt-In Features to Enable

- [x] Automated error & crash issue reporting (`automated_error_reporting`)
- [x] Redacted diagnostic data reporting (`diagnostic_reporting`)

### Mandatory Maintainer Confirmations

- [x] I am the repository owner (`issue author == repository owner`) and authorize official HA Sentinel catalog inclusion.
- [x] I acknowledge the residual risk that masked/redacted data could still leak in unusual edge cases.
- [x] I am willing to test and maintain HA Sentinel compatibility for this repository.
- [x] I acknowledge the residual risk of issue spamming despite HA Sentinel's deduplication, cooldown, and flood-breaker safeguards.
"""


def test_intake_ownership_and_checkbox_guardrails() -> None:
    """Reject non-owner submissions, missing checkboxes, and invalid repo names."""
    # Non-owner must fail
    ok, res = intake.validate_and_extract(
        action="add", issue_author="Stranger", issue_body=SAMPLE_ADD_BODY
    )
    assert ok is False
    assert any("Ownership" in e for e in res["errors"])

    # Unchecked confirmation must fail
    bad_body = SAMPLE_ADD_BODY.replace(
        "- [x] I acknowledge the residual risk of issue spamming",
        "- [ ] I acknowledge the residual risk of issue spamming",
    )
    ok2, res2 = intake.validate_and_extract(
        action="add", issue_author="FaserF", issue_body=bad_body
    )
    assert ok2 is False
    assert any("confirmation" in e.lower() for e in res2["errors"])

    # Valid owner + mocked GitHub metadata succeeds
    with (
        patch.object(
            intake,
            "_gh_get",
            return_value={"full_name": "FaserF/ha-demo", "owner": {"login": "FaserF"}},
        ),
        patch.object(
            intake,
            "_detect_repo_metadata",
            return_value=("demo", "Demo Integration", False),
        ),
    ):
        ok3, res3 = intake.validate_and_extract(
            action="add", issue_author="FaserF", issue_body=SAMPLE_ADD_BODY
        )
    assert ok3 is True
    assert res3["repository"] == "FaserF/ha-demo"
    assert res3["domain"] == "demo"


def test_render_discovery_pr_universal_ast_injection(tmp_path: Path) -> None:
    """Universal discovery PR generator safely adapts to any HA integration structure."""
    comp_dir = tmp_path / "custom_components" / "my_custom_sensor"
    comp_dir.mkdir(parents=True)
    (comp_dir / "manifest.json").write_text(
        json.dumps(
            {
                "domain": "my_custom_sensor",
                "name": "My Custom Sensor",
                "version": "1.2.3",
                "documentation": "https://github.com/FaserF/ha-my-custom-sensor",
            }
        ),
        encoding="utf-8",
    )
    (comp_dir / "__init__.py").write_text(
        '''"""My custom integration."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up entry."""
    hass.data.setdefault("my_custom_sensor", {})
    return True
''',
        encoding="utf-8",
    )

    info = renderer.inject_into_target_repo(tmp_path)
    assert info["domain"] == "my_custom_sensor"
    assert (comp_dir / "ha_sentinel_discovery.py").is_file()
    init_text = (comp_dir / "__init__.py").read_text(encoding="utf-8")
    assert "async_register_with_ha_sentinel" in init_text
    assert "async_create_background_task" in init_text

    # Idempotent second run
    info2 = renderer.inject_into_target_repo(tmp_path)
    assert info2["init_modified"] == "already_present"

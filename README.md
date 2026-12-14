<p align="center">
  <img src="docs/assets/banner.png" alt="HA Sentinel Banner" width="100%" />
</p>

# HA Sentinel

<!-- ha-marketplace:exclude-start -->
[![CI](https://github.com/FaserF/ha-sentinel/actions/workflows/ci.yml/badge.svg)](https://github.com/FaserF/ha-sentinel/actions/workflows/ci.yml)
[![Linter](https://github.com/FaserF/ha-sentinel/actions/workflows/linter.yml/badge.svg)](https://github.com/FaserF/ha-sentinel/actions/workflows/linter.yml)
[![GitHub Release](https://img.shields.io/github/v/release/FaserF/ha-sentinel?style=flat-square)](https://github.com/FaserF/ha-sentinel/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
<!-- ha-marketplace:exclude-end -->

**HA Sentinel** is a Home Assistant 2026.12+ guardian integration providing **automated deduplicated issue & diagnostic reporting**, **4-layer fail-closed privacy redaction**, **anonymous opt-in GitHub Discussions analytics**, and **100% dynamic custom integration security & compatibility analysis** (OSV.dev + GitHub Advisory Database + release freshness + HA hygiene).

---

## Key Capabilities

- **Modular Operational Profiles** (`profiles/`)
  - **Automated Error & Diagnostic Reporting** (`automated_error_reporting`): Opt-in automated crash/error & redacted diagnostic reporting for supported integrations.
  - **Automated Anonymous Data Analytics** (`automated_data_analytics`): Periodic anonymous usage counters reported strictly via GitHub Discussions on a configurable cooldown (default: `14` days).
  - **Developer Mode** (`developer`): Integration & HA App developer mode supporting own repositories, `-dev`/`#edge` builds, and private repositories.
- **Persistent, Privacy-Safe Instance ID**
  - Deterministically derived (`ha-xxxx-xxxx`, e.g. `ha-4f9a-c21e`) via SHA-256 from Home Assistant's core instance UUID. Remains identical across HA Sentinel reinstalls without ever exposing your raw HA UUID.
- **GitHub OAuth Device Flow Default (Zero Relay, Zero Repo Secrets)**
  - Works out of the box for any public GitHub repository with native HA 2026.12 progress UX (`verification_uri` + `user_code`).
  - Supports **PAT** and **GitHub App (PEM)** as secondary auth methods for private repositories and developer setups, plus **multi-account routing** (mapping UI stays hidden when only 1 account is configured).
- **HACS-Style Remote Catalog, 100% Automatic `FaserF/*` Support & Opt-In Repairs**
  - Loads official catalogs (`catalog/integrations.json`, `catalog/addons.json`, `catalog/analytics.json`) via ETag caching with bundled fallback.
  - Any installed integration pointing to `github.com/FaserF/*` is automatically treated as officially supported—even brand-new repos before catalog inclusion.
  - Supports universal `SOURCE_INTEGRATION_DISCOVERY` ([docs/INTEGRATION_DISCOVERY.md](docs/INTEGRATION_DISCOVERY.md)) and automatic HA Repairs opt-in prompts with a mandatory 3-point **Untested-Repo Warning Gate** for unlisted 3rd-party repositories.
- **Smart Deduplication & Lifecycle Notifications**
  - **Exact match:** Never duplicates; posts `Encountered same issue on instance <instance_id>`.
  - **Similar match:** Never duplicates; posts a concise redacted comment with `<instance_id>`.
  - **Issue-Created Notification (opt-out):** HA notification with issue title and direct link whenever an issue is autonomously opened.
  - **Issue-Resolved Notification (per-repo opt-in):** Notifies you in HA once a tracked reported issue closes.
  - **Dual Options Architecture:** Global Options Flow + native HA 2026.12 per-repository `ConfigSubentryFlow`.
- **4-Layer Fail-Closed Privacy & Redaction Pipeline**
  - Dynamic secret harvester + built-in regex scrubbers + custom user rules + Layer 4 fail-closed Pre-Flight Leak Guard. Full details in [docs/PRIVACY_AND_REDACTION.md](docs/PRIVACY_AND_REDACTION.md).
- **100% Dynamic Custom Integration Security Analyzer (Zero Hardcoded CVEs)**
  - Queries **OSV.dev** (`querybatch`) for `manifest.json` Python dependencies, **GitHub Advisory Database (GHSA)** + Releases/Tags (outdated, archived, unmaintained repos), and **HA 2026.12** manifest hygiene checks on a configurable interval (default: 24h), exposed via sensors, `binary_sensor`, HA Repairs, and the embedded HA Sentinel sidebar panel.

---

## GitHub Authentication Setup

### 1. GitHub OAuth Device Flow (Default — Public Repositories)

HA Sentinel ships with a pre-configured public GitHub OAuth App Client ID (`Ov23liE95Rkax0xQLKIe`) using RFC 8628 Device Flow (no client secret, no central relay server).

- Select **GitHub OAuth Device Flow** during setup, open the displayed GitHub URL, and enter the one-time user code.
- **Want to use your own OAuth App?**
  1. Go to **GitHub -> Settings -> Developer settings -> OAuth Apps -> New OAuth App**.
  2. Set Homepage & Callback URL to your repository URL and check **Enable Device Flow**.
  3. Copy the public **Client ID** (do not generate a client secret) and enter it in HA Sentinel's Device Flow step.

### 2. Personal Access Token (PAT) & GitHub App (Private Repositories & Developers)

Private repositories are supported **only for repositories you own**:

- **Fine-grained PAT:** Grant `Issues: Read and write` and `Metadata: Read-only` on the repositories you own.
- **Classic PAT:** Grant `repo` scope (or `public_repo` for public repositories only).
- **GitHub App (PEM):** Configure App ID, Installation ID (auto-detected if omitted), and private key PEM for bot-attributed reporting.

---

## Supported Functions & Services

| Service | Description |
|---|---|
| `ha_sentinel.scan_now` | Refresh remote catalog, discovery, secrets, and poll Supervisor add-on logs. |
| `ha_sentinel.test_redaction` | Test the 4-layer redaction pipeline and Leak Guard on sample text (returns response). |
| `ha_sentinel.preview_draft` | Render a sanitized issue preview and duplicate check without posting (returns response). |
| `ha_sentinel.approve_draft` | Approve and publish a queued draft. |
| `ha_sentinel.dismiss_draft` | Dismiss a queued draft permanently. |
| `ha_sentinel.clear_cooldowns` | Clear local deduplication cooldowns. |
| `ha_sentinel.run_security_scan` | Run live OSV.dev, GHSA, release freshness, and HA 2026.12 hygiene analysis now. |
| `ha_sentinel.report_analytics` | Trigger anonymous GitHub Discussions analytics check-ins for opted-in integrations. |

---

## Onboarding Your Integration or Add-on

- See [SUPPORTED_INTEGRATIONS.md](SUPPORTED_INTEGRATIONS.md) for all officially validated repositories.
- Open a **Support Add** or **Analytics Add** issue using this repository's GitHub Issue Templates (must be opened by the repository owner).
- Read [docs/INTEGRATION_DISCOVERY.md](docs/INTEGRATION_DISCOVERY.md) for the zero-dependency `SOURCE_INTEGRATION_DISCOVERY` helper.

---

<!-- ha-marketplace:exclude-start -->
## Installation

### Via Home Assistant Marketplace (fka HACS) (Recommended)

1. Open Home Assistant Marketplace (fka HACS) -> **Integrations** -> 3-dot menu -> **Custom repositories**.
2. Add `https://github.com/FaserF/ha-sentinel` with category **Integration**.
3. Install **HA Sentinel** and restart Home Assistant.

### Manual Installation

1. Download `ha_sentinel.zip` from [Releases](https://github.com/FaserF/ha-sentinel/releases).
2. Extract into `<config>/custom_components/ha_sentinel/`.
3. Restart Home Assistant.
<!-- ha-marketplace:exclude-end -->

## Removal

1. Go to **Settings -> Devices & services -> HA Sentinel** -> 3-dot menu -> **Delete**.
2. Uninstall via Home Assistant Marketplace (fka HACS) or remove `<config>/custom_components/ha_sentinel/` and restart Home Assistant.

## Known Limitations & Data Updates

- Custom integration logs are captured live in memory after startup (with one-time recent core log backfill on HAOS).
- Add-on monitoring requires Home Assistant Supervisor.
- Remote catalogs, repository metadata, issue templates, and security scans use ETag/TTL caching to protect GitHub API quotas.

## Troubleshooting

- **Pending Drafts not posting:** Check if **Global Dry-Run** or `approval` mode is active (see **Settings -> System -> Repairs** or the **HA Sentinel** sidebar panel).
- **Leak Guard blocked a report:** Run `ha_sentinel.test_redaction` to inspect unmasked tokens and add custom redaction rules in Options if needed.
- **Untested 3rd-party repo will not enable:** Confirm the untested-repository warning checkbox inside the repository's Config Subentry or target options.

## License

Distributed under the [MIT License](LICENSE).

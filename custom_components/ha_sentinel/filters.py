"""Configurable local, transient, and custom error filtering."""

from __future__ import annotations

import re
from typing import Any

from .const import (
    CONF_CUSTOM_IGNORE_PATTERNS,
    CONF_IGNORE_AUTH_ERRORS,
    CONF_IGNORE_LIFECYCLE_ERRORS,
    CONF_IGNORE_NETWORK_ERRORS,
    CONF_IGNORE_RATE_LIMIT_ERRORS,
    CONF_TARGET_OVERRIDES,
    DEFAULT_IGNORE_AUTH_ERRORS,
    DEFAULT_IGNORE_LIFECYCLE_ERRORS,
    DEFAULT_IGNORE_NETWORK_ERRORS,
    DEFAULT_IGNORE_RATE_LIMIT_ERRORS,
    LOGGER,
)
from .models import LogEvent, TargetOverride

NETWORK_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\bClientConnector(?:Error|DNSError)\b", re.IGNORECASE),
    re.compile(
        r"\b(?:ClientOSError|ServerDisconnectedError|ClientTimeout)\b", re.IGNORECASE
    ),
    re.compile(
        r"\b(?:ConnectionRefusedError|ConnectionResetError|BrokenPipeError)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:socket\.gaierror|TimeoutError|asyncio\.TimeoutError)\b", re.IGNORECASE
    ),
    re.compile(
        r"Name or service not known|Temporary failure in name resolution", re.IGNORECASE
    ),
    re.compile(
        r"Cannot connect to host|Host is unreachable|Network is unreachable|No route to host",
        re.IGNORECASE,
    ),
    re.compile(r"context deadline exceeded|Client\.Timeout exceeded", re.IGNORECASE),
    re.compile(
        r"(?:status(?:\s+code)?|HTTP(?:\s+Error)?|error)\s*['\":\s]*(?:502|503|504)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:Bad Gateway|Service Unavailable|Gateway Timeout)\b", re.IGNORECASE
    ),
    re.compile(
        r"Unable to discover the device|is not reachable|Connection error (?:updating|fetching)",
        re.IGNORECASE,
    ),
    re.compile(
        r"Timeout connecting to\b|timed out while\b|\[Errno (?:101|104|110|111|113)\]",
        re.IGNORECASE,
    ),
    re.compile(
        r"\((?:101|104|110|111|113):\s*(?:Connection reset|Connection refused|Connection timed out|No route to host|Network is unreachable)",
        re.IGNORECASE,
    ),
    re.compile(
        r"SSL_(?:write|read|do_handshake)\(\)\s+failed|SSL:\s*RECORD_LAYER_FAILURE|upstream prematurely closed connection|while connecting to upstream|while sending to client",
        re.IGNORECASE,
    ),
    re.compile(
        r'open\(\)\s+"[^"]+"\s+failed\s+\(2:\s*No such file or directory\)',
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:Error|Timeout(?:\s+error)?)\s+(?:communicating with|connecting to|fetching)\b|\bRequest timeout\b|\bConnection timeout\b|\bi/o timeout\b|\bdial tcp\b|Network error contacting\b|\bTimeout fetching\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\berror in sending keep\s*alive\b|\btimed out waiting for message\b|\bstream errored out\b|WhatsApp server rejected message with error:\s*\d+\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\bAttempt \d+ failed (?:fetching|updating|connecting)\b|\bBackground (?:provider )?refresh failed\b|\bConnection closed event received\b",
        re.IGNORECASE,
    ),
)

AUTH_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(
        r"\b(?:ConfigEntryAuthFailed|InvalidAuth|AuthenticationError)\b", re.IGNORECASE
    ),
    re.compile(
        r"(?:HTTP(?:\s+Error)?|status(?:\s+code)?)\s*['\":\s]*(?:401|403)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"INVALID USERNAME/PASSWORD|Invalid credentials|Authentication failed",
        re.IGNORECASE,
    ),
    re.compile(
        r"session expired|token expired|invalid_grant|unauthorized", re.IGNORECASE
    ),
    re.compile(r"Please re-authenticate", re.IGNORECASE),
)

RATE_LIMIT_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(
        r"(?:HTTP(?:\s+Error)?|status(?:\s+code)?)\s*['\":\s]*429\b", re.IGNORECASE
    ),
    re.compile(r"\bToo Many Requests\b|rate limit exceeded", re.IGNORECASE),
)

LIFECYCLE_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(
        r"\bCancelledError\b|Task was destroyed|Event loop is closed", re.IGNORECASE
    ),
    re.compile(r"Home Assistant is shutting down", re.IGNORECASE),
    re.compile(
        r"EMERGENCY LOAD SHEDDING ACTIVATED|temporarily suspended to prevent system freeze",
        re.IGNORECASE,
    ),
    re.compile(r"[\u2500-\u257f]{5,}"),
    re.compile(
        r"This App has failed to start \d+ times consecutively",
        re.IGNORECASE,
    ),
    re.compile(
        r"event stream connection failed;\s*retrying:",
        re.IGNORECASE,
    ),
    re.compile(
        r"Worker \d+ has no heartbeat \(\d+ seconds\)",
        re.IGNORECASE,
    ),
)


def _compile_custom_patterns(raw: Any) -> list[re.Pattern[str]]:
    """Compile user-defined regex list safely."""
    patterns: list[str] = []
    if isinstance(raw, list):
        patterns = [str(p).strip() for p in raw if str(p).strip()]
    elif isinstance(raw, str):
        patterns = [line.strip() for line in raw.splitlines() if line.strip()]

    compiled: list[re.Pattern[str]] = []
    for pat in patterns:
        try:
            compiled.append(re.compile(pat, re.IGNORECASE))
        except re.error as err:
            LOGGER.warning("Ignoring invalid custom filter regex %r: %s", pat, err)
    return compiled


class ErrorFilter:
    """Filters out local connectivity, auth, rate-limit, and user-ignored errors."""

    def __init__(self, config: dict[str, Any]) -> None:
        """Initialize filter flags and custom regex patterns."""
        self.update_config(config)

    def update_config(self, config: dict[str, Any]) -> None:
        """Reload filter toggles and compiled custom patterns."""
        self._ignore_network = bool(
            config.get(CONF_IGNORE_NETWORK_ERRORS, DEFAULT_IGNORE_NETWORK_ERRORS)
        )
        self._ignore_auth = bool(
            config.get(CONF_IGNORE_AUTH_ERRORS, DEFAULT_IGNORE_AUTH_ERRORS)
        )
        self._ignore_rate_limit = bool(
            config.get(CONF_IGNORE_RATE_LIMIT_ERRORS, DEFAULT_IGNORE_RATE_LIMIT_ERRORS)
        )
        self._ignore_lifecycle = bool(
            config.get(CONF_IGNORE_LIFECYCLE_ERRORS, DEFAULT_IGNORE_LIFECYCLE_ERRORS)
        )
        self._custom_patterns = _compile_custom_patterns(
            config.get(CONF_CUSTOM_IGNORE_PATTERNS)
        )
        raw_overrides = config.get(CONF_TARGET_OVERRIDES) or {}
        self._per_target_patterns: dict[str, list[re.Pattern[str]]] = {}
        for tkey, ov_raw in raw_overrides.items():
            ov = TargetOverride.from_dict(ov_raw)
            if ov.ignore_patterns:
                self._per_target_patterns[tkey] = _compile_custom_patterns(
                    ov.ignore_patterns
                )

    def classify(self, event: LogEvent) -> Any:
        """Return structured ClassificationResult for an event (custom rules + classifier)."""
        from .classifier import (
            CATEGORY_LEARNED_SUPPRESSED,
            ClassificationResult,
            classify_log_event,
        )

        haystack = f"{event.exception_type}\n{event.message}\n{event.traceback}"
        for pat in self._custom_patterns:
            if pat.search(haystack):
                return ClassificationResult(
                    category=CATEGORY_LEARNED_SUPPRESSED,
                    confidence=1.0,
                    reason="custom_ignore_pattern",
                    should_report_github=False,
                )
        for pat in self._per_target_patterns.get(event.target_key, ()):
            if pat.search(haystack):
                return ClassificationResult(
                    category=CATEGORY_LEARNED_SUPPRESSED,
                    confidence=1.0,
                    reason="target_ignore_pattern",
                    should_report_github=False,
                )

        return classify_log_event(
            event,
            ignore_network=self._ignore_network,
            ignore_auth=self._ignore_auth,
            ignore_rate_limit=self._ignore_rate_limit,
            ignore_lifecycle=self._ignore_lifecycle,
        )

    def should_ignore(self, event: LogEvent) -> tuple[bool, str | None]:
        """Return (True, reason) if event matches an ignored local/transient category."""
        res = self.classify(event)
        if not res.should_report_github:
            return True, str(res.reason)
        return False, None

"""Adaptive self-learning engine for HA Sentinel (learns from dismissals & GitHub outcomes)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from .dedup import normalize_error_text
from .models import LogEvent


@dataclass
class LearnedRule:
    """Learned suppression or classification adjustment rule."""

    signature: str
    target_key: str
    sample_message: str
    dismissals: int = 0
    invalid_closes: int = 0
    suppressed: bool = False
    updated_at: str = ""

    def to_dict(self) -> dict[str, Any]:
        """Serialize learned rule for persistent storage and UI."""
        return {
            "signature": self.signature,
            "target_key": self.target_key,
            "sample_message": self.sample_message,
            "dismissals": self.dismissals,
            "invalid_closes": self.invalid_closes,
            "suppressed": self.suppressed,
            "updated_at": self.updated_at,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> LearnedRule:
        """Deserialize learned rule from storage."""
        return cls(
            signature=str(data["signature"]),
            target_key=str(data.get("target_key") or ""),
            sample_message=str(data.get("sample_message") or "")[:200],
            dismissals=int(data.get("dismissals", 0)),
            invalid_closes=int(data.get("invalid_closes", 0)),
            suppressed=bool(data.get("suppressed", False)),
            updated_at=str(data.get("updated_at") or ""),
        )


def compute_learning_signature(
    target_key: str, message: str, exc_type: str = ""
) -> str:
    """Compute a normalized, human-readable pattern signature for adaptive learning."""
    norm = normalize_error_text(message)[:140]
    exc = exc_type.strip().lower()
    return f"{target_key}|{exc}|{norm}"


class AdaptiveLearningEngine:
    """Learns from user draft dismissals and GitHub issue close outcomes."""

    def __init__(self, rules: dict[str, LearnedRule] | None = None) -> None:
        """Initialize adaptive learning engine with persisted rules dict."""
        self.rules: dict[str, LearnedRule] = rules if rules is not None else {}

    def is_suppressed(self, event: LogEvent) -> LearnedRule | None:
        """Return matching active LearnedRule if this error pattern was learned as noise."""
        sig = compute_learning_signature(
            event.target_key, event.message, event.exception_type
        )
        rule = self.rules.get(sig)
        if rule is not None and rule.suppressed:
            return rule
        return None

    def record_dismissal(
        self,
        target_key: str,
        message: str,
        exc_type: str = "",
        *,
        threshold: int = 2,
    ) -> LearnedRule:
        """Learn from a user dismissing a draft; auto-suppress after threshold dismissals."""
        sig = compute_learning_signature(target_key, message, exc_type)
        rule = self.rules.get(sig) or LearnedRule(
            signature=sig,
            target_key=target_key,
            sample_message=message.strip()[:180],
        )
        rule.dismissals += 1
        rule.updated_at = datetime.now(UTC).isoformat()
        if rule.dismissals >= threshold:
            rule.suppressed = True
        self.rules[sig] = rule
        return rule

    def record_github_outcome(
        self,
        target_key: str,
        title: str,
        *,
        state_reason: str = "",
        labels: list[str] | None = None,
    ) -> LearnedRule | None:
        """Learn from GitHub issue closure outcomes (not_planned/invalid/wontfix vs completed)."""
        norm_labels = {str(lbl).strip().lower() for lbl in (labels or [])}
        reason_low = state_reason.strip().lower()
        sig = compute_learning_signature(target_key, title)

        if reason_low == "not_planned" or bool(
            norm_labels & {"invalid", "wontfix", "local-issue", "question"}
        ):
            rule = self.rules.get(sig) or LearnedRule(
                signature=sig,
                target_key=target_key,
                sample_message=title.strip()[:180],
            )
            rule.invalid_closes += 1
            rule.suppressed = True
            rule.updated_at = datetime.now(UTC).isoformat()
            self.rules[sig] = rule
            return rule

        if reason_low == "completed" and sig in self.rules:
            self.rules[sig].suppressed = False
            self.rules[sig].updated_at = datetime.now(UTC).isoformat()
            return self.rules[sig]

        return None

    def delete_rule(self, signature: str) -> bool:
        """Delete a learned rule by signature."""
        return self.rules.pop(signature, None) is not None

    def clear_all(self) -> None:
        """Reset all learned rules."""
        self.rules.clear()

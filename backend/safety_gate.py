"""Voice & Gesture Safety Gate: Mandatory Yes/No confirmation before risky actions."""

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional
import uuid


@dataclass
class PendingAction:
    token: str
    action_type: str
    summary: str
    payload: Dict[str, Any]
    expires_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc) + timedelta(seconds=90))


class SafetyGate:
    def __init__(self):
        self._pending: Optional[PendingAction] = None

    @property
    def has_pending(self) -> bool:
        if not self._pending:
            return False
        if datetime.now(timezone.utc) > self._pending.expires_at:
            self._pending = None
            return False
        return True

    def get_pending(self) -> Optional[PendingAction]:
        return self._pending if self.has_pending else None

    def stage(self, action_type: str, summary: str, payload: Dict[str, Any]) -> PendingAction:
        self._pending = PendingAction(token=uuid.uuid4().hex[:8], action_type=action_type, summary=summary, payload=payload)
        return self._pending

    def consume_decision(self, user_text: str) -> Optional[Dict[str, Any]]:
        if not self.has_pending:
            return None
        lower = user_text.strip().lower()
        yes_words = {"yes", "yeah", "yep", "confirm", "approve", "approved", "proceed", "thumbs_up"}
        no_words = {"no", "nope", "cancel", "abort", "stop", "deny", "fist"}
        action = self._pending
        if any(w == lower or lower.startswith(w + " ") for w in yes_words):
            self._pending = None
            return {"decision": "approved", "action": action}
        if any(w == lower or lower.startswith(w + " ") for w in no_words):
            self._pending = None
            return {"decision": "denied", "action": action}
        return {"decision": "unclear", "action": action}

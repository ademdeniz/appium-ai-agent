"""
In-memory session store for agent runs.

Each session tracks:
  - status: pending | running | completed | failed
  - events: list of streamed reasoning steps
  - result: final agent summary
"""

from dataclasses import dataclass, field
from typing import List, Optional, Literal
from datetime import datetime
import uuid

Status = Literal["pending", "running", "completed", "failed"]


@dataclass
class AgentEvent:
    type: str          # "thought" | "tool_call" | "tool_result" | "answer" | "error"
    content: str
    tool: Optional[str] = None
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())


@dataclass
class Session:
    id: str
    test_name: str
    platform: str
    status: Status
    events: List[AgentEvent] = field(default_factory=list)
    result: Optional[str] = None
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    completed_at: Optional[str] = None


class SessionStore:
    def __init__(self):
        self._sessions: dict[str, Session] = {}

    def create(self, test_name: str, platform: str) -> Session:
        session = Session(
            id=str(uuid.uuid4()),
            test_name=test_name,
            platform=platform,
            status="pending",
        )
        self._sessions[session.id] = session
        return session

    def get(self, session_id: str) -> Optional[Session]:
        return self._sessions.get(session_id)

    def all(self) -> List[Session]:
        return sorted(self._sessions.values(),
                      key=lambda s: s.created_at, reverse=True)

    def add_event(self, session_id: str, event: AgentEvent) -> None:
        session = self._sessions.get(session_id)
        if session:
            session.events.append(event)

    def update_status(self, session_id: str, status: Status,
                      result: Optional[str] = None) -> None:
        session = self._sessions.get(session_id)
        if session:
            session.status = status
            if result:
                session.result = result
            if status in ("completed", "failed"):
                session.completed_at = datetime.utcnow().isoformat()


# Global singleton
store = SessionStore()

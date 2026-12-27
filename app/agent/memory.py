
import asyncio

from dataclasses import dataclass, field
from time import monotonic
from uuid import UUID, uuid4


SESSION_TTL_SECONDS = 3600
MAX_SESSIONS = 1000


@dataclass
class Conversation:

    user_id: UUID

    id: UUID = field(default_factory=uuid4)

    history: list = field(default_factory=list)

    constraints: dict = field(default_factory=dict)

    pending_confirmation: dict | None = None

    last_activity: float = field(
        default_factory=monotonic
    )

    lock: asyncio.Lock = field(
        default_factory=asyncio.Lock
    )


class ConversationStore:

    def __init__(self):

        self.sessions: dict[
            UUID, Conversation
        ] = {}

    def cleanup(self):

        now = monotonic()

        expired = [
            session_id
            for session_id, conversation
            in self.sessions.items()
            if (
                now - conversation.last_activity
                > SESSION_TTL_SECONDS
                and not conversation.lock.locked()
            )
        ]

        for session_id in expired:

            self.sessions.pop(
                session_id,
                None,
            )

    def create(self, user_id: UUID):

        self.cleanup()

        if len(self.sessions) >= MAX_SESSIONS:

            raise RuntimeError(
                "Conversation capacity reached"
            )

        conversation = Conversation(
            user_id=user_id,
        )

        self.sessions[
            conversation.id
        ] = conversation

        return conversation

    def get(
        self,
        user_id: UUID,
        conversation_id: UUID,
    ):

        self.cleanup()

        conversation = self.sessions.get(
            conversation_id
        )

        if (
            conversation is None
            or conversation.user_id != user_id
        ):

            raise ValueError(
                "Conversation not found or expired"
            )

        conversation.last_activity = monotonic()

        return conversation


conversation_store = ConversationStore()

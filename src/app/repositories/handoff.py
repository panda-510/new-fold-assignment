from uuid import uuid4

from app.core.config import Settings
from app.schemas.tools import CreateHandoffTicketOutput


class HandoffRepository:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def create_ticket(self) -> CreateHandoffTicketOutput:
        return CreateHandoffTicketOutput(
            ticket_id=f"handoff_{uuid4().hex[:10]}",
            status="queued",
            queue=self._settings.handoff_queue_name,
        )

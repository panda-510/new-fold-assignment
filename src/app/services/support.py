from app.schemas.agent import AgentRequest, AgentResponse
from app.services.orchestrator import SupportAgentOrchestrator


class SupportAgentService:
    def __init__(self, orchestrator: SupportAgentOrchestrator) -> None:
        self._orchestrator = orchestrator

    async def respond(self, request: AgentRequest) -> AgentResponse:
        return await self._orchestrator.respond(request)

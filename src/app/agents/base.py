from abc import ABC, abstractmethod
from semantic_kernel import Kernel

from app.schemas.agent import AgentRequest, AgentResponse, TriageDecision


class BaseAgent(ABC):
    def __init__(self, kernel: Kernel | None = None) -> None:
        self._kernel = kernel

    @abstractmethod
    async def handle(self, request: AgentRequest, triage: TriageDecision) -> AgentResponse:
        raise NotImplementedError


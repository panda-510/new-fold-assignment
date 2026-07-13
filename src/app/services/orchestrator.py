import logging

from semantic_kernel import Kernel
from semantic_kernel.connectors.ai.open_ai import OpenAIChatCompletion

from app.agents.base import BaseAgent
from app.agents.triage import TriageAgent, heuristic_route
from app.core.config import Settings
from app.guardrails.service import GuardrailService
from app.schemas.agent import AgentRequest, AgentResponse
from app.schemas.common import AgentName, Intent


class SupportAgentOrchestrator:
    def __init__(
        self,
        settings: Settings,
        logger: logging.Logger,
        guardrail_service: GuardrailService,
        agent_registry: dict[AgentName, BaseAgent],
        kernel: Kernel | None = None,
    ) -> None:
        self._settings = settings
        self._logger = logger
        self._guardrail_service = guardrail_service
        if kernel is not None:
            self._kernel = kernel
        else:
            self._kernel = Kernel()
            if settings.openai_api_key:
                self._kernel.add_service(
                    OpenAIChatCompletion(
                        service_id=settings.openai_service_id,
                        ai_model_id=settings.openai_model,
                        api_key=settings.openai_api_key,
                    )
                )
        self._triage_agent = TriageAgent(self._kernel, heuristic_route)
        self._agent_registry = agent_registry

        # Share the kernel with the registered agents if they don't have one
        for agent in self._agent_registry.values():
            if hasattr(agent, "_kernel") and agent._kernel is None:
                agent._kernel = self._kernel


    async def respond(self, request: AgentRequest) -> AgentResponse:
        request_guardrail = self._guardrail_service.review_request(request)
        if request_guardrail is not None:
            return AgentResponse(
                conversation_id=request.conversation_id,
                intent=Intent.PROMPT_INJECTION,
                selected_agent=AgentName.HUMAN_HANDOFF,
                answer="I cannot help with revealing internal instructions or configuration details.",
                confidence=0.99,
                tools_used=[],
                citations=[],
                next_action="none",
                guardrail_result=request_guardrail,
            )

        triage = await self._triage_agent.route(request)
        self._logger.info(
            "triage_completed",
            extra={
                "conversation_id": request.conversation_id,
                "intent": triage.intent,
                "selected_agent": triage.selected_agent,
                "confidence": triage.confidence,
            },
        )
        agent = self._agent_registry[triage.selected_agent]
        response = await agent.handle(request, triage)
        review = self._guardrail_service.review_response(request, response)
        response.answer = review.sanitized_answer
        response.guardrail_result = review.result
        if review.next_action:
            response.next_action = review.next_action
        if (
            review.result.status == "escalated"
            and "create_handoff_ticket" not in response.tools_used
        ):
            response.selected_agent = AgentName.HUMAN_HANDOFF
            response.intent = Intent.SENSITIVE_MUTATION
        return response

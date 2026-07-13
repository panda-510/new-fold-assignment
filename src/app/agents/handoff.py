from app.agents.base import BaseAgent
from app.schemas.agent import AgentRequest, AgentResponse, TriageDecision
from app.schemas.common import Citation
from app.schemas.tools import CreateHandoffTicketInput
from app.tools.handoff import CreateHandoffTicketTool
from semantic_kernel import Kernel
from semantic_kernel.functions import KernelArguments

HANDOFF_PROMPT = """
You are the HumanHandoffAgent for Pagila, a movie streaming and rental platform.
Format a customer-friendly response informing the user that their request is being escalated to human support.

Query: "{{$message}}"
Ticket ID: {{$ticket_id}}
Queue: {{$queue}}

Explain politely that a ticket has been created and a support representative will follow up with them shortly.
Keep your response concise, helpful, and under 2 sentences.
"""


class HumanHandoffAgent(BaseAgent):
    def __init__(self, tool: CreateHandoffTicketTool, kernel: Kernel | None = None) -> None:
        super().__init__(kernel)
        self._tool = tool

    async def handle(self, request: AgentRequest, triage: TriageDecision) -> AgentResponse:
        result, trace = self._tool.run(
            request.conversation_id,
            CreateHandoffTicketInput(
                summary=request.message,
                reason=triage.reason,
                customer_id=request.customer_id,
                conversation_id=request.conversation_id,
            ),
        )

        answer = None
        if self._kernel and self._kernel.services:
            try:
                llm_response = await self._kernel.invoke_prompt(
                    prompt=HANDOFF_PROMPT,
                    arguments=KernelArguments(
                        message=request.message,
                        ticket_id=result.ticket_id,
                        queue=result.queue,
                    ),
                )
                answer = str(llm_response).strip()
            except Exception:
                pass

        if answer is None:
            answer = (
                f"I have created a human support handoff ticket ({result.ticket_id}). "
                "A support specialist will follow up."
            )

        return AgentResponse(
            conversation_id=request.conversation_id,
            intent=triage.intent,
            selected_agent=triage.selected_agent,
            answer=answer,
            confidence=triage.confidence,
            tools_used=[trace.tool_name],
            citations=[
                Citation(
                    source_id=result.ticket_id,
                    title="Handoff ticket",
                    location=result.queue,
                )
            ],
            next_action="await_human_support",
            guardrail_result={"status": "pending", "reason": "pending", "flags": []},
        )


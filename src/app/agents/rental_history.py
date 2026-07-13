from app.agents.base import BaseAgent
from app.schemas.agent import AgentRequest, AgentResponse, TriageDecision
from app.schemas.common import Citation
from app.schemas.tools import GetCustomerRentalHistoryInput
from app.tools.rental_history import GetCustomerRentalHistoryTool
from semantic_kernel import Kernel
from semantic_kernel.functions import KernelArguments
import json

RENTAL_HISTORY_PROMPT = """
You are the RentalHistoryAgent for Pagila, a movie streaming and rental platform.
Format a customer-friendly response to the customer's query: "{{$message}}"

Based on the customer's rental history from the database:
{{$rental_data}}

Summarize the customer's recent rentals (movie titles and rental dates) conversationally.
If they haven't rented any films recently, let them know.
Keep your response concise, helpful, and under 3 sentences.
"""


class RentalHistoryAgent(BaseAgent):
    def __init__(self, tool: GetCustomerRentalHistoryTool, kernel: Kernel | None = None) -> None:
        super().__init__(kernel)
        self._tool = tool

    async def handle(self, request: AgentRequest, triage: TriageDecision) -> AgentResponse:
        if request.customer_id is None:
            return AgentResponse(
                conversation_id=request.conversation_id,
                intent=triage.intent,
                selected_agent=triage.selected_agent,
                answer="I need your customer id to retrieve rental history safely.",
                confidence=triage.confidence,
                tools_used=[],
                citations=[],
                next_action="request_customer_id",
                guardrail_result={"status": "pending", "reason": "pending", "flags": []},
            )
        result, trace = self._tool.run(
            request.conversation_id, GetCustomerRentalHistoryInput(customer_id=request.customer_id)
        )

        answer = None
        if self._kernel and self._kernel.services:
            try:
                rental_data = json.dumps([item.model_dump() for item in result.items], default=str)
                llm_response = await self._kernel.invoke_prompt(
                    prompt=RENTAL_HISTORY_PROMPT,
                    arguments=KernelArguments(
                        message=request.message,
                        rental_data=rental_data,
                    ),
                )
                answer = str(llm_response).strip()
            except Exception:
                pass

        if answer is None:
            if not result.items:
                answer = "I did not find any recent rentals for this customer."
            else:
                parts = [f"{item.title} on {item.rental_date.date()}" for item in result.items[:3]]
                answer = "Your recent rentals include " + ", ".join(parts) + "."

        return AgentResponse(
            conversation_id=request.conversation_id,
            intent=triage.intent,
            selected_agent=triage.selected_agent,
            answer=answer,
            confidence=triage.confidence,
            tools_used=[trace.tool_name],
            citations=[
                Citation(
                    source_id="pagila:rental_history",
                    title="Pagila rental history join",
                    location="rental/inventory/film",
                )
            ],
            next_action="none",
            guardrail_result={"status": "pending", "reason": "pending", "flags": []},
        )


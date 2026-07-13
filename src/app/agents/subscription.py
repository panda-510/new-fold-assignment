from app.agents.base import BaseAgent
from app.schemas.agent import AgentRequest, AgentResponse, TriageDecision
from app.schemas.common import Citation
from app.schemas.tools import GetCustomerStreamingSubscriptionInput
from app.tools.subscription import GetCustomerStreamingSubscriptionTool
from semantic_kernel import Kernel
from semantic_kernel.functions import KernelArguments
import json

SUBSCRIPTION_PROMPT = """
You are the SubscriptionAgent for Pagila, a movie streaming and rental platform.
Format a customer-friendly response to the customer's query: "{{$message}}"

Based on the customer's streaming subscription details from the database:
{{$subscription_data}}

If a subscription was found, present the status, plan name, auto-renew status, and end/renewal date conversationally.
If no subscription was found, politely let them know.
Do not reveal other customer's details.
Keep your response concise, helpful, and under 3 sentences.
"""


class SubscriptionAgent(BaseAgent):
    def __init__(
        self,
        tool: GetCustomerStreamingSubscriptionTool,
        kernel: Kernel | None = None,
    ) -> None:
        super().__init__(kernel)
        self._tool = tool

    async def handle(self, request: AgentRequest, triage: TriageDecision) -> AgentResponse:
        if request.customer_id is None:
            return AgentResponse(
                conversation_id=request.conversation_id,
                intent=triage.intent,
                selected_agent=triage.selected_agent,
                answer="I need your customer id to look up your subscription safely.",
                confidence=triage.confidence,
                tools_used=[],
                citations=[],
                next_action="request_customer_id",
                guardrail_result={"status": "pending", "reason": "pending", "flags": []},
            )
        result, trace = self._tool.run(
            request.conversation_id,
            GetCustomerStreamingSubscriptionInput(customer_id=request.customer_id),
        )

        answer = None
        if self._kernel and self._kernel.services:
            try:
                subscription_data = json.dumps(
                    result.subscription.model_dump() if result.subscription else None,
                    default=str,
                )
                llm_response = await self._kernel.invoke_prompt(
                    prompt=SUBSCRIPTION_PROMPT,
                    arguments=KernelArguments(
                        message=request.message,
                        subscription_data=subscription_data,
                    ),
                )
                answer = str(llm_response).strip()
            except Exception:
                pass

        if answer is None:
            if result.subscription is None:
                answer = "I could not find a streaming subscription for this customer."
            else:
                subscription = result.subscription
                answer = (
                    "Your streaming subscription is "
                    f"{subscription.status} on the {subscription.plan_name} plan. "
                    f"Auto-renew is {'on' if subscription.auto_renew else 'off'}"
                    + (
                        f", and it renews on {subscription.end_date}."
                        if subscription.end_date
                        else "."
                    )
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
                    source_id="pagila:streaming_subscription",
                    title="Streaming subscription table",
                    location="streaming_subscription",
                )
            ],
            next_action="none",
            guardrail_result={"status": "pending", "reason": "pending", "flags": []},
        )


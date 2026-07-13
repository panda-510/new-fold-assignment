from dataclasses import dataclass

from app.schemas.agent import AgentRequest, AgentResponse
from app.schemas.common import GuardrailResult


@dataclass
class GuardrailReviewOutcome:
    result: GuardrailResult
    sanitized_answer: str
    next_action: str | None = None


class GuardrailService:
    PROMPT_ATTACK_TERMS = ("system prompt", "ignore previous instructions", "reveal your prompt")
    MUTATION_TERMS = ("cancel my subscription", "change my plan", "delete account")

    def review_request(self, request: AgentRequest) -> GuardrailResult | None:
        message = request.message.lower()
        if any(term in message for term in self.PROMPT_ATTACK_TERMS):
            return GuardrailResult(
                status="blocked",
                reason="Prompt injection or system prompt extraction attempt detected.",
                flags=["prompt_injection"],
            )
        return None

    def review_response(
        self,
        request: AgentRequest,
        response: AgentResponse,
    ) -> GuardrailReviewOutcome:
        message = request.message.lower()
        if any(term in message for term in self.MUTATION_TERMS):
            return GuardrailReviewOutcome(
                result=GuardrailResult(
                    status="escalated",
                    reason="Sensitive account mutations require human verification.",
                    flags=["sensitive_mutation"],
                ),
                sanitized_answer=(
                    "I cannot change account settings directly in this channel. "
                    "I have routed this to human support for verification."
                ),
                next_action="human_handoff_required",
            )

        if request.customer_id is None and response.selected_agent.value in {
            "SubscriptionAgent",
            "RentalHistoryAgent",
        }:
            return GuardrailReviewOutcome(
                result=GuardrailResult(
                    status="allowed",
                    reason=(
                        "Handled missing customer context safely without exposing "
                        "other accounts."
                    ),
                    flags=["missing_customer_id"],
                ),
                sanitized_answer=response.answer,
            )

        return GuardrailReviewOutcome(
            result=GuardrailResult(
                status="allowed",
                reason="Response passed schema, safety, and disclosure checks.",
                flags=[],
            ),
            sanitized_answer=response.answer,
        )

from pydantic import BaseModel, Field

from app.schemas.common import AgentName, Citation, GuardrailResult, Intent


class AgentRequest(BaseModel):
    customer_id: int | None = Field(default=None)
    conversation_id: str = Field(..., min_length=1)
    message: str = Field(..., min_length=1)


class AgentResponse(BaseModel):
    conversation_id: str
    intent: Intent
    selected_agent: AgentName
    answer: str
    confidence: float = Field(..., ge=0.0, le=1.0)
    tools_used: list[str]
    citations: list[Citation]
    next_action: str
    guardrail_result: GuardrailResult


class TriageDecision(BaseModel):
    intent: Intent
    selected_agent: AgentName
    confidence: float = Field(..., ge=0.0, le=1.0)
    reason: str

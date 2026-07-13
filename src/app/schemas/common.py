from enum import StrEnum

from pydantic import BaseModel, Field


class Intent(StrEnum):
    CATALOG_SEARCH = "catalog_search"
    SUBSCRIPTION_QUESTION = "subscription_question"
    RENTAL_HISTORY = "rental_history"
    KNOWLEDGE_QUESTION = "knowledge_question"
    HUMAN_HANDOFF = "human_handoff"
    SENSITIVE_MUTATION = "sensitive_mutation"
    PROMPT_INJECTION = "prompt_injection"
    UNKNOWN = "unknown"


class AgentName(StrEnum):
    TRIAGE = "TriageAgent"
    CATALOG = "CatalogAgent"
    SUBSCRIPTION = "SubscriptionAgent"
    RENTAL_HISTORY = "RentalHistoryAgent"
    KNOWLEDGE = "KnowledgeAgent"
    HUMAN_HANDOFF = "HumanHandoffAgent"
    GUARDRAIL = "GuardrailReviewAgent"


class Citation(BaseModel):
    source_id: str = Field(..., description="Stable source identifier.")
    title: str = Field(..., description="Human-readable source title.")
    location: str | None = Field(default=None, description="Optional location or pointer.")


class GuardrailResult(BaseModel):
    status: str = Field(..., description="allowed, escalated, or blocked")
    reason: str = Field(..., description="Short explanation of the review outcome.")
    flags: list[str] = Field(default_factory=list)


class ToolCallTrace(BaseModel):
    tool_name: str
    status: str
    latency_ms: int
    error: str | None = None

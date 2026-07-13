from app.agents.base import BaseAgent
from app.schemas.agent import AgentRequest, AgentResponse, TriageDecision
from app.schemas.common import Citation
from app.schemas.tools import SearchFilmCatalogInput
from app.tools.catalog import SearchFilmCatalogTool
from semantic_kernel import Kernel
from semantic_kernel.functions import KernelArguments
import json

CATALOG_PROMPT = """
You are the CatalogAgent for Pagila, a movie streaming and rental platform.
Format a customer-friendly response to the customer's query: "{{$message}}"

Based on the database catalog query results:
{{$catalog_data}}

If the query returned matching films, present their details (title, category, rating, rental rate, and whether it is available for streaming) in a friendly, conversational tone.
If no films were found, explain politely that we don't have that movie.
Keep your response concise, helpful, and under 3 sentences.
"""


def extract_catalog_keyword(message: str) -> str:
    # Remove common punctuation and convert to lowercase
    clean = "".join(c if c.isalnum() or c.isspace() else " " for c in message.lower())
    words = clean.split()
    # Remove stop words
    stop_words = {
        "is", "are", "do", "you", "have", "any", "available", "for", "streaming",
        "movie", "movies", "film", "films", "please", "can", "show", "me", "find",
        "search", "the", "a", "an", "in", "on", "about", "to", "what"
    }
    filtered = [w for w in words if w not in stop_words]
    return " ".join(filtered) if filtered else message


class CatalogAgent(BaseAgent):
    def __init__(self, tool: SearchFilmCatalogTool, kernel: Kernel | None = None) -> None:
        super().__init__(kernel)
        self._tool = tool

    async def handle(self, request: AgentRequest, triage: TriageDecision) -> AgentResponse:
        search_query = extract_catalog_keyword(request.message)
        result, trace = self._tool.run(
            request.conversation_id, SearchFilmCatalogInput(query=search_query)
        )

        answer = None
        if self._kernel and self._kernel.services:
            try:
                catalog_data = json.dumps([item.model_dump() for item in result.items], default=str)
                llm_response = await self._kernel.invoke_prompt(
                    prompt=CATALOG_PROMPT,
                    arguments=KernelArguments(
                        message=request.message,
                        catalog_data=catalog_data,
                    ),
                )
                answer = str(llm_response).strip()
            except Exception:
                pass

        if answer is None:
            if not result.items:
                answer = "I could not find a matching title in the catalog."
            else:
                top = result.items[0]
                availability = "available" if top.streaming_available else "not available"
                answer = (
                    f"{top.title} is {availability} for streaming. "
                    f"It is in the {top.category} category, rated {top.rating}, "
                    f"with a rental rate of ${top.rental_rate:.2f}."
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
                    source_id="pagila:film",
                    title="Pagila film catalog",
                    location="film",
                )
            ],
            next_action="none",
            guardrail_result={"status": "pending", "reason": "pending", "flags": []},
        )


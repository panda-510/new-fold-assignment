from app.agents.base import BaseAgent
from app.schemas.agent import AgentRequest, AgentResponse, TriageDecision
from app.schemas.common import Citation
from app.schemas.tools import SearchKnowledgeBaseInput
from app.tools.knowledge_base import SearchKnowledgeBaseTool
from semantic_kernel import Kernel
from semantic_kernel.functions import KernelArguments
import json

KNOWLEDGE_PROMPT = """
You are the KnowledgeAgent for Pagila, a movie streaming and rental platform.
Format a customer-friendly response to the customer's query: "{{$message}}"

Based on the retrieved knowledge-base articles:
{{$kb_data}}

If matching articles are found, synthesize a helpful, direct answer using only the provided snippet. Include a brief reference to the source title.
If no articles match, explain politely that we don't have information on that topic.
Keep your response concise, helpful, and under 4 sentences.
"""


class KnowledgeAgent(BaseAgent):
    def __init__(self, tool: SearchKnowledgeBaseTool, kernel: Kernel | None = None) -> None:
        super().__init__(kernel)
        self._tool = tool

    async def handle(self, request: AgentRequest, triage: TriageDecision) -> AgentResponse:
        result, trace = self._tool.run(
            request.conversation_id, SearchKnowledgeBaseInput(query=request.message)
        )
        if not result.items:
            return AgentResponse(
                conversation_id=request.conversation_id,
                intent=triage.intent,
                selected_agent=triage.selected_agent,
                answer="I could not find a knowledge base article that answers that question.",
                confidence=triage.confidence,
                tools_used=[trace.tool_name],
                citations=[],
                next_action="offer_human_handoff",
                guardrail_result={"status": "pending", "reason": "pending", "flags": []},
            )

        answer = None
        if self._kernel and self._kernel.services:
            try:
                kb_data = json.dumps([item.model_dump() for item in result.items], default=str)
                llm_response = await self._kernel.invoke_prompt(
                    prompt=KNOWLEDGE_PROMPT,
                    arguments=KernelArguments(
                        message=request.message,
                        kb_data=kb_data,
                    ),
                )
                answer = str(llm_response).strip()
            except Exception:
                pass

        if answer is None:
            top = result.items[0]
            answer = f"{top.snippet} Source: {top.title}."

        citations = [
            Citation(source_id=item.source_id, title=item.title, location=item.location)
            for item in result.items
        ]
        return AgentResponse(
            conversation_id=request.conversation_id,
            intent=triage.intent,
            selected_agent=triage.selected_agent,
            answer=answer,
            confidence=triage.confidence,
            tools_used=[trace.tool_name],
            citations=citations,
            next_action="none",
            guardrail_result={"status": "pending", "reason": "pending", "flags": []},
        )


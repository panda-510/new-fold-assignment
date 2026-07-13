import logging

from app.repositories.knowledge_base import KnowledgeBaseRepository
from app.schemas.tools import SearchKnowledgeBaseInput, SearchKnowledgeBaseOutput
from app.tools.base import BaseTool
from app.tools.contracts import ToolContractMetadata


class SearchKnowledgeBaseTool(BaseTool[SearchKnowledgeBaseInput, SearchKnowledgeBaseOutput]):
    input_model = SearchKnowledgeBaseInput
    metadata = ToolContractMetadata(
        name="search_kb",
        description="Search local knowledge base articles for support guidance.",
        input_schema=SearchKnowledgeBaseInput.model_json_schema(),
        output_schema=SearchKnowledgeBaseOutput.model_json_schema(),
        error_behavior="Returns an empty list when no articles match.",
        auth_requirement="No customer data required.",
        ownership_boundary="Knowledge base domain / local markdown articles",
    )

    def __init__(self, logger: logging.Logger, repository: KnowledgeBaseRepository) -> None:
        super().__init__(logger)
        self._repository = repository

    def _execute(self, payload: SearchKnowledgeBaseInput) -> SearchKnowledgeBaseOutput:
        return SearchKnowledgeBaseOutput(items=self._repository.search(payload.query))

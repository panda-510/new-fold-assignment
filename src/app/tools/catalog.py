import logging

from sqlalchemy.orm import Session, sessionmaker

from app.repositories.catalog import CatalogRepository
from app.schemas.tools import SearchFilmCatalogInput, SearchFilmCatalogOutput
from app.tools.base import BaseTool
from app.tools.contracts import ToolContractMetadata


class SearchFilmCatalogTool(BaseTool[SearchFilmCatalogInput, SearchFilmCatalogOutput]):
    input_model = SearchFilmCatalogInput
    metadata = ToolContractMetadata(
        name="search_film_catalog",
        description="Search the Pagila film catalog by title or category.",
        input_schema=SearchFilmCatalogInput.model_json_schema(),
        output_schema=SearchFilmCatalogOutput.model_json_schema(),
        error_behavior="Raises database error if the query cannot be completed.",
        auth_requirement="Requires trusted internal service context.",
        ownership_boundary="Catalog domain / Pagila read-only access",
    )

    def __init__(
        self,
        logger: logging.Logger,
        session_factory: sessionmaker[Session],
        repository: CatalogRepository,
    ) -> None:
        super().__init__(logger)
        self._session_factory = session_factory
        self._repository = repository

    def _execute(self, payload: SearchFilmCatalogInput) -> SearchFilmCatalogOutput:
        with self._session_factory() as session:
            return SearchFilmCatalogOutput(items=self._repository.search(session, payload.query))

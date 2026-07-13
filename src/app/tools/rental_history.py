import logging

from sqlalchemy.orm import Session, sessionmaker

from app.repositories.rental_history import RentalHistoryRepository
from app.schemas.tools import GetCustomerRentalHistoryInput, GetCustomerRentalHistoryOutput
from app.tools.base import BaseTool
from app.tools.contracts import ToolContractMetadata


class GetCustomerRentalHistoryTool(
    BaseTool[GetCustomerRentalHistoryInput, GetCustomerRentalHistoryOutput]
):
    input_model = GetCustomerRentalHistoryInput
    metadata = ToolContractMetadata(
        name="get_customer_rental_history",
        description="Return recent rentals for the provided customer id.",
        input_schema=GetCustomerRentalHistoryInput.model_json_schema(),
        output_schema=GetCustomerRentalHistoryOutput.model_json_schema(),
        error_behavior=(
            "Returns an empty list when a customer has no rentals; raises on DB failure."
        ),
        auth_requirement="Requires trusted internal service context and a customer id.",
        ownership_boundary="Rental history domain / Pagila read-only access",
    )

    def __init__(
        self,
        logger: logging.Logger,
        session_factory: sessionmaker[Session],
        repository: RentalHistoryRepository,
    ) -> None:
        super().__init__(logger)
        self._session_factory = session_factory
        self._repository = repository

    def _execute(self, payload: GetCustomerRentalHistoryInput) -> GetCustomerRentalHistoryOutput:
        with self._session_factory() as session:
            items = self._repository.get_recent(session, payload.customer_id, payload.limit)
            return GetCustomerRentalHistoryOutput(items=items)

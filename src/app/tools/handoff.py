import logging

from app.repositories.handoff import HandoffRepository
from app.schemas.tools import CreateHandoffTicketInput, CreateHandoffTicketOutput
from app.tools.base import BaseTool
from app.tools.contracts import ToolContractMetadata


class CreateHandoffTicketTool(BaseTool[CreateHandoffTicketInput, CreateHandoffTicketOutput]):
    input_model = CreateHandoffTicketInput
    metadata = ToolContractMetadata(
        name="create_handoff_ticket",
        description="Simulate human support escalation by creating a queue ticket.",
        input_schema=CreateHandoffTicketInput.model_json_schema(),
        output_schema=CreateHandoffTicketOutput.model_json_schema(),
        error_behavior="Raises when ticket creation fails.",
        auth_requirement="Trusted internal service context.",
        ownership_boundary="Support operations / simulated queue",
    )

    def __init__(self, logger: logging.Logger, repository: HandoffRepository) -> None:
        super().__init__(logger)
        self._repository = repository

    def _execute(self, payload: CreateHandoffTicketInput) -> CreateHandoffTicketOutput:
        return self._repository.create_ticket()

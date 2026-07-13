import logging

from sqlalchemy.orm import Session, sessionmaker

from app.repositories.subscription import SubscriptionRepository
from app.schemas.tools import (
    GetCustomerStreamingSubscriptionInput,
    GetCustomerStreamingSubscriptionOutput,
)
from app.tools.base import BaseTool
from app.tools.contracts import ToolContractMetadata


class GetCustomerStreamingSubscriptionTool(
    BaseTool[GetCustomerStreamingSubscriptionInput, GetCustomerStreamingSubscriptionOutput]
):
    input_model = GetCustomerStreamingSubscriptionInput
    metadata = ToolContractMetadata(
        name="get_customer_streaming_subscription",
        description="Fetch the latest streaming subscription for a customer.",
        input_schema=GetCustomerStreamingSubscriptionInput.model_json_schema(),
        output_schema=GetCustomerStreamingSubscriptionOutput.model_json_schema(),
        error_behavior="Returns null subscription when no record exists; raises on DB failure.",
        auth_requirement="Requires trusted internal service context and a customer id.",
        ownership_boundary="Subscription domain / Pagila extension tables",
    )

    def __init__(
        self,
        logger: logging.Logger,
        session_factory: sessionmaker[Session],
        repository: SubscriptionRepository,
    ) -> None:
        super().__init__(logger)
        self._session_factory = session_factory
        self._repository = repository

    def _execute(
        self, payload: GetCustomerStreamingSubscriptionInput
    ) -> GetCustomerStreamingSubscriptionOutput:
        with self._session_factory() as session:
            subscription = self._repository.get_by_customer_id(session, payload.customer_id)
            return GetCustomerStreamingSubscriptionOutput(subscription=subscription)

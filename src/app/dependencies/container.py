import logging
from dataclasses import dataclass

from sqlalchemy.engine import Engine
from sqlalchemy.orm import sessionmaker
from semantic_kernel import Kernel
from semantic_kernel.connectors.ai.open_ai import OpenAIChatCompletion

from app.agents.catalog import CatalogAgent
from app.agents.handoff import HumanHandoffAgent
from app.agents.knowledge import KnowledgeAgent
from app.agents.rental_history import RentalHistoryAgent
from app.agents.subscription import SubscriptionAgent
from app.core.config import Settings
from app.db.session import build_engine, build_session_factory
from app.guardrails.service import GuardrailService
from app.repositories.catalog import CatalogRepository
from app.repositories.handoff import HandoffRepository
from app.repositories.knowledge_base import KnowledgeBaseRepository
from app.repositories.rental_history import RentalHistoryRepository
from app.repositories.subscription import SubscriptionRepository
from app.schemas.common import AgentName
from app.services.orchestrator import SupportAgentOrchestrator
from app.services.support import SupportAgentService
from app.tools.catalog import SearchFilmCatalogTool
from app.tools.handoff import CreateHandoffTicketTool
from app.tools.knowledge_base import SearchKnowledgeBaseTool
from app.tools.rental_history import GetCustomerRentalHistoryTool
from app.tools.subscription import GetCustomerStreamingSubscriptionTool


@dataclass
class ApplicationContainer:
    settings: Settings
    support_service: SupportAgentService
    engine: Engine
    session_factory: sessionmaker

    @classmethod
    def build(cls, settings: Settings) -> "ApplicationContainer":
        logger = logging.getLogger("app")
        engine = build_engine(settings)
        session_factory = build_session_factory(engine)

        # Initialize the Semantic Kernel and register LLM services
        kernel = Kernel()
        if settings.openai_api_key:
            kernel.add_service(
                OpenAIChatCompletion(
                    service_id=settings.openai_service_id,
                    ai_model_id=settings.openai_model,
                    api_key=settings.openai_api_key,
                )
            )

        catalog_tool = SearchFilmCatalogTool(logger, session_factory, CatalogRepository())
        subscription_tool = GetCustomerStreamingSubscriptionTool(
            logger, session_factory, SubscriptionRepository()
        )
        rental_history_tool = GetCustomerRentalHistoryTool(
            logger, session_factory, RentalHistoryRepository()
        )
        knowledge_tool = SearchKnowledgeBaseTool(
            logger, KnowledgeBaseRepository(settings.kb_directory)
        )
        handoff_tool = CreateHandoffTicketTool(logger, HandoffRepository(settings))

        orchestrator = SupportAgentOrchestrator(
            settings=settings,
            logger=logger,
            guardrail_service=GuardrailService(),
            agent_registry={
                AgentName.CATALOG: CatalogAgent(catalog_tool, kernel),
                AgentName.SUBSCRIPTION: SubscriptionAgent(subscription_tool, kernel),
                AgentName.RENTAL_HISTORY: RentalHistoryAgent(rental_history_tool, kernel),
                AgentName.KNOWLEDGE: KnowledgeAgent(knowledge_tool, kernel),
                AgentName.HUMAN_HANDOFF: HumanHandoffAgent(handoff_tool, kernel),
            },
            kernel=kernel,
        )
        return cls(
            settings=settings,
            support_service=SupportAgentService(orchestrator),
            engine=engine,
            session_factory=session_factory,
        )


    async def shutdown(self) -> None:
        self.engine.dispose()

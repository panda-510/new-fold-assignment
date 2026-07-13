import logging

from app.core.config import get_settings
from app.core.logging import configure_logging
from app.db.session import build_engine, build_session_factory
from app.mcp.server import PagilaSupportMcpServer
from app.repositories.catalog import CatalogRepository
from app.repositories.subscription import SubscriptionRepository
from app.tools.catalog import SearchFilmCatalogTool
from app.tools.subscription import GetCustomerStreamingSubscriptionTool


def main() -> None:
    settings = get_settings()
    configure_logging(settings)
    logger = logging.getLogger("pagila-support-mcp")
    engine = build_engine(settings)
    session_factory = build_session_factory(engine)
    server = PagilaSupportMcpServer(
        catalog_tool=SearchFilmCatalogTool(logger, session_factory, CatalogRepository()),
        subscription_tool=GetCustomerStreamingSubscriptionTool(
            logger, session_factory, SubscriptionRepository()
        ),
    )
    server.serve()


if __name__ == "__main__":
    main()

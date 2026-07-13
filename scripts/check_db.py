from sqlalchemy import text

from app.core.config import get_settings
from app.db.session import build_engine


def main() -> None:
    settings = get_settings()
    engine = build_engine(settings)
    try:
        with engine.connect() as connection:
            current_database = connection.execute(text("select current_database()")).scalar_one()
            film_count = connection.execute(text("select count(*) from film")).scalar_one()
            has_streaming_column = connection.execute(
                text(
                    """
                    SELECT EXISTS (
                        SELECT 1
                        FROM information_schema.columns
                        WHERE table_schema = 'public'
                          AND table_name = 'film'
                          AND column_name = 'streaming_available'
                    )
                    """
                )
            ).scalar_one()
            has_subscription_table = connection.execute(
                text(
                    """
                    SELECT EXISTS (
                        SELECT 1
                        FROM information_schema.tables
                        WHERE table_schema = 'public'
                          AND table_name = 'streaming_subscription'
                    )
                    """
                )
            ).scalar_one()
            print(
                "Database connection succeeded:",
                {
                    "database": current_database,
                    "film_count": film_count,
                    "has_streaming_available_column": has_streaming_column,
                    "has_streaming_subscription_table": has_subscription_table,
                    "sqlalchemy_url": settings.sqlalchemy_database_url,
                },
            )
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()

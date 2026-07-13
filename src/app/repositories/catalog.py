from sqlalchemy import text
from sqlalchemy.orm import Session

from app.schemas.tools import FilmCatalogItem


class CatalogRepository:
    def _has_streaming_available_column(self, session: Session) -> bool:
        sql = text(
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
        return bool(session.execute(sql).scalar())

    def search(self, session: Session, query: str) -> list[FilmCatalogItem]:
        if self._has_streaming_available_column(session):
            sql = text(
                """
                SELECT
                    f.title,
                    c.name AS category,
                    f.rating,
                    f.rental_rate,
                    f.streaming_available
                FROM film AS f
                JOIN film_category AS fc ON fc.film_id = f.film_id
                JOIN category AS c ON c.category_id = fc.category_id
                WHERE f.title ILIKE :pattern OR c.name ILIKE :pattern
                ORDER BY
                    CASE WHEN lower(f.title) = lower(:query) THEN 0 ELSE 1 END,
                    f.title ASC
                LIMIT 10
                """
            )
        else:
            sql = text(
                """
                SELECT
                    f.title,
                    c.name AS category,
                    f.rating,
                    f.rental_rate,
                    FALSE AS streaming_available
                FROM film AS f
                JOIN film_category AS fc ON fc.film_id = f.film_id
                JOIN category AS c ON c.category_id = fc.category_id
                WHERE f.title ILIKE :pattern OR c.name ILIKE :pattern
                ORDER BY
                    CASE WHEN lower(f.title) = lower(:query) THEN 0 ELSE 1 END,
                    f.title ASC
                LIMIT 10
                """
            )

        rows = session.execute(sql, {"pattern": f"%{query}%", "query": query}).mappings().all()
        return [FilmCatalogItem(**row) for row in rows]

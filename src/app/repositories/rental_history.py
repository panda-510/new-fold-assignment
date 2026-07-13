from sqlalchemy import text
from sqlalchemy.orm import Session

from app.schemas.tools import RentalHistoryItem


class RentalHistoryRepository:
    def get_recent(self, session: Session, customer_id: int, limit: int) -> list[RentalHistoryItem]:
        sql = text(
            """
            SELECT
                f.title,
                r.rental_date,
                r.return_date,
                f.rating,
                c.name AS category
            FROM customer AS cu
            JOIN rental AS r ON r.customer_id = cu.customer_id
            JOIN inventory AS i ON i.inventory_id = r.inventory_id
            JOIN film AS f ON f.film_id = i.film_id
            JOIN film_category AS fc ON fc.film_id = f.film_id
            JOIN category AS c ON c.category_id = fc.category_id
            WHERE cu.customer_id = :customer_id
            ORDER BY r.rental_date DESC
            LIMIT :limit
            """
        )
        rows = session.execute(sql, {"customer_id": customer_id, "limit": limit}).mappings().all()
        return [RentalHistoryItem(**row) for row in rows]

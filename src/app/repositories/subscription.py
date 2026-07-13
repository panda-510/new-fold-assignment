from sqlalchemy import text
from sqlalchemy.orm import Session

from app.schemas.tools import StreamingSubscriptionRecord


class SubscriptionRepository:
    def _has_subscription_table(self, session: Session) -> bool:
        sql = text(
            """
            SELECT EXISTS (
                SELECT 1
                FROM information_schema.tables
                WHERE table_schema = 'public'
                  AND table_name = 'streaming_subscription'
            )
            """
        )
        return bool(session.execute(sql).scalar())

    def get_by_customer_id(
        self,
        session: Session,
        customer_id: int,
    ) -> StreamingSubscriptionRecord | None:
        if not self._has_subscription_table(session):
            return None

        sql = text(
            """
            SELECT id, customer_id, plan_name, status, start_date, end_date, auto_renew
            FROM streaming_subscription
            WHERE customer_id = :customer_id
            ORDER BY id DESC
            LIMIT 1
            """
        )
        row = session.execute(sql, {"customer_id": customer_id}).mappings().first()
        return StreamingSubscriptionRecord(**row) if row else None

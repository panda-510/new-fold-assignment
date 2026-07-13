from datetime import date, datetime

from pydantic import BaseModel, Field


class SearchFilmCatalogInput(BaseModel):
    query: str = Field(..., min_length=1)


class FilmCatalogItem(BaseModel):
    title: str
    category: str
    rating: str
    rental_rate: float
    streaming_available: bool


class SearchFilmCatalogOutput(BaseModel):
    items: list[FilmCatalogItem]


class GetCustomerStreamingSubscriptionInput(BaseModel):
    customer_id: int = Field(..., ge=1)


class StreamingSubscriptionRecord(BaseModel):
    id: int
    customer_id: int
    plan_name: str
    status: str
    start_date: date
    end_date: date | None
    auto_renew: bool


class GetCustomerStreamingSubscriptionOutput(BaseModel):
    subscription: StreamingSubscriptionRecord | None


class GetCustomerRentalHistoryInput(BaseModel):
    customer_id: int = Field(..., ge=1)
    limit: int = Field(default=5, ge=1, le=20)


class RentalHistoryItem(BaseModel):
    title: str
    rental_date: datetime
    return_date: datetime | None
    rating: str
    category: str


class GetCustomerRentalHistoryOutput(BaseModel):
    items: list[RentalHistoryItem]


class SearchKnowledgeBaseInput(BaseModel):
    query: str = Field(..., min_length=1)


class KnowledgeBaseItem(BaseModel):
    source_id: str
    title: str
    snippet: str
    location: str


class SearchKnowledgeBaseOutput(BaseModel):
    items: list[KnowledgeBaseItem]


class CreateHandoffTicketInput(BaseModel):
    summary: str = Field(..., min_length=5)
    reason: str = Field(..., min_length=3)
    customer_id: int | None = None
    conversation_id: str = Field(..., min_length=1)


class CreateHandoffTicketOutput(BaseModel):
    ticket_id: str
    status: str
    queue: str

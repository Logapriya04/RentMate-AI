from datetime import date, datetime
from typing import Literal, Optional
from pydantic import BaseModel, Field


class RentPaymentCreateRequest(BaseModel):
    property_id: int
    tenant_id: int
    month: str = Field(..., min_length=7, max_length=7, description="Format: YYYY-MM")
    amount_due: float = Field(..., gt=0)
    amount_paid: float = Field(default=0.0, ge=0)
    payment_date: Optional[date] = None
    payment_method: Optional[str] = Field(default=None, max_length=50)
    status: Optional[Literal["paid", "partial", "pending", "overdue"]] = None
    notes: Optional[str] = None


class RentPaymentResponse(BaseModel):
    id: int
    owner_id: int
    property_id: int
    tenant_id: int
    month: str
    amount_due: float
    amount_paid: float
    payment_date: Optional[date] = None
    payment_method: Optional[str] = None
    status: str
    notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
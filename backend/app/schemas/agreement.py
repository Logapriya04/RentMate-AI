from datetime import date, datetime
from typing import Optional
from pydantic import BaseModel


class AgreementResponse(BaseModel):
    id: int
    owner_id: int
    property_id: int
    tenant_id: Optional[int] = None
    title: str
    file_name: str
    extracted_text: Optional[str] = None
    monthly_rent: Optional[float] = None
    deposit_amount: Optional[float] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    notice_period: Optional[str] = None
    ai_summary: Optional[str] = None
    ai_analysis_json: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
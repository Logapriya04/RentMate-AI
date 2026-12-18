from datetime import datetime
from typing import Literal, Optional
from pydantic import BaseModel, Field


class ComplaintStatusUpdateRequest(BaseModel):
    status: Literal["open", "in_progress", "resolved"]
    owner_response: Optional[str] = None


class ComplaintResponse(BaseModel):
    id: int
    owner_id: int
    property_id: int
    tenant_id: int
    category: str
    title: str
    description: str
    image_url: Optional[str] = None
    status: str
    owner_response: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
from datetime import date, datetime
from typing import Literal, Optional
from pydantic import BaseModel, Field


class TenantCreateRequest(BaseModel):
    property_id: int
    user_id: Optional[int] = None  # Optional: link to registered tenant user account
    full_name: str = Field(..., min_length=2, max_length=120)
    email: str = Field(..., min_length=5, max_length=255)
    phone: str = Field(..., min_length=7, max_length=20)
    emergency_contact: Optional[str] = Field(default=None, max_length=20)
    move_in_date: date
    move_out_date: Optional[date] = None


class TenantUpdateRequest(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    email: Optional[str] = Field(default=None, min_length=5, max_length=255)
    phone: Optional[str] = Field(default=None, min_length=7, max_length=20)
    emergency_contact: Optional[str] = Field(default=None, max_length=20)
    move_in_date: Optional[date] = None
    move_out_date: Optional[date] = None
    status: Optional[Literal["active", "moved_out"]] = None


class TenantResponse(BaseModel):
    id: int
    owner_id: int
    property_id: int
    user_id: Optional[int] = None
    full_name: str
    email: str
    phone: str
    emergency_contact: Optional[str] = None
    move_in_date: date
    move_out_date: Optional[date] = None
    status: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
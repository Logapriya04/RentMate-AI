from datetime import datetime
from typing import Literal, Optional
from pydantic import BaseModel, Field


class PropertyCreateRequest(BaseModel):
    title: str = Field(..., min_length=2, max_length=150)
    address: str = Field(..., min_length=5)
    city: str = Field(..., min_length=2, max_length=100)
    property_type: str = Field(default="Apartment", max_length=50)
    rent_amount: float = Field(..., gt=0)
    deposit_amount: float = Field(..., ge=0)
    amenities: Optional[str] = None
    occupancy_status: Literal["vacant", "occupied"] = "vacant"


class PropertyUpdateRequest(BaseModel):
    title: Optional[str] = Field(default=None, min_length=2, max_length=150)
    address: Optional[str] = Field(default=None, min_length=5)
    city: Optional[str] = Field(default=None, min_length=2, max_length=100)
    property_type: Optional[str] = Field(default=None, max_length=50)
    rent_amount: Optional[float] = Field(default=None, gt=0)
    deposit_amount: Optional[float] = Field(default=None, ge=0)
    amenities: Optional[str] = None
    occupancy_status: Optional[Literal["vacant", "occupied"]] = None


class PropertyResponse(BaseModel):
    id: int
    owner_id: int
    title: str
    address: str
    city: str
    property_type: str
    rent_amount: float
    deposit_amount: float
    amenities: Optional[str] = None
    occupancy_status: str
    photo_url: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
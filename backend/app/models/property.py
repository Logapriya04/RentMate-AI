from datetime import datetime, timezone
from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, String, Text

from app.database import Base


class Property(Base):
    __tablename__ = "properties"

    id = Column(Integer, primary_key=True, index=True)
    owner_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(150), nullable=False)
    address = Column(Text, nullable=False)
    city = Column(String(100), nullable=False)
    property_type = Column(String(50), nullable=False, default="Apartment")  # Apartment, House, Villa, etc.
    rent_amount = Column(Float, nullable=False)
    deposit_amount = Column(Float, nullable=False)
    amenities = Column(Text, nullable=True)  # Comma-separated amenities
    occupancy_status = Column(String(20), nullable=False, default="vacant")  # vacant, occupied
    photo_url = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
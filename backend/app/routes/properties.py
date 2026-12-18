import os
import uuid
from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.property import Property
from app.models.user import User
from app.schemas.property import (
    PropertyCreateRequest,
    PropertyResponse,
    PropertyUpdateRequest,
)
from app.services.auth_service import get_current_user, require_owner

router = APIRouter(prefix="/api/properties", tags=["Properties"])

UPLOAD_DIR = os.path.join("uploads", "properties")
ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}


@router.post("", response_model=PropertyResponse, status_code=status.HTTP_201_CREATED)
def create_property(
    payload: PropertyCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_owner),
):
    prop = Property(
        owner_id=current_user.id,
        title=payload.title.strip(),
        address=payload.address.strip(),
        city=payload.city.strip(),
        property_type=payload.property_type.strip(),
        rent_amount=payload.rent_amount,
        deposit_amount=payload.deposit_amount,
        amenities=payload.amenities.strip() if payload.amenities else None,
        occupancy_status=payload.occupancy_status,
    )
    db.add(prop)
    db.commit()
    db.refresh(prop)
    return prop


@router.get("", response_model=list[PropertyResponse])
def list_properties(
    city: Optional[str] = Query(default=None),
    occupancy_status: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Property)
    if current_user.role == "owner":
        query = query.filter(Property.owner_id == current_user.id)
    if city:
        query = query.filter(Property.city.ilike(f"%{city.strip()}%"))
    if occupancy_status:
        query = query.filter(Property.occupancy_status == occupancy_status.strip().lower())
    return query.order_by(Property.created_at.desc()).all()


@router.get("/{property_id}", response_model=PropertyResponse)
def get_property(
    property_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    prop = db.query(Property).filter(Property.id == property_id).first()
    if not prop:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Property not found")
    if current_user.role == "owner" and prop.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to view this property")
    return prop


@router.put("/{property_id}", response_model=PropertyResponse)
def update_property(
    property_id: int,
    payload: PropertyUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_owner),
):
    prop = db.query(Property).filter(Property.id == property_id).first()
    if not prop:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Property not found")
    if prop.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to update this property")

    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        if isinstance(value, str):
            value = value.strip()
        setattr(prop, field, value)

    db.commit()
    db.refresh(prop)
    return prop


@router.delete("/{property_id}")
def delete_property(
    property_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_owner),
):
    prop = db.query(Property).filter(Property.id == property_id).first()
    if not prop:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Property not found")
    if prop.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to delete this property")

    db.delete(prop)
    db.commit()
    return {"message": "Property deleted successfully"}


@router.post("/{property_id}/photo", response_model=PropertyResponse)
async def upload_property_photo(
    property_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_owner),
):
    prop = db.query(Property).filter(Property.id == property_id).first()
    if not prop:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Property not found")
    if prop.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to update this property")

    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only JPG, JPEG, PNG, and WEBP images are allowed",
        )

    os.makedirs(UPLOAD_DIR, exist_ok=True)
    filename = f"{property_id}_{uuid.uuid4().hex}{ext}"
    file_path = os.path.join(UPLOAD_DIR, filename)

    content = await file.read()
    with open(file_path, "wb") as f:
        f.write(content)

    prop.photo_url = f"/uploads/properties/{filename}"
    db.commit()
    db.refresh(prop)
    return prop
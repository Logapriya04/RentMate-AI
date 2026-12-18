from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.property import Property
from app.models.tenant import Tenant
from app.models.user import User
from app.schemas.tenant import (
    TenantCreateRequest,
    TenantResponse,
    TenantUpdateRequest,
)
from app.services.auth_service import get_current_user, require_owner

router = APIRouter(prefix="/api/tenants", tags=["Tenants"])


@router.post("", response_model=TenantResponse, status_code=status.HTTP_201_CREATED)
def add_tenant(
    payload: TenantCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_owner),
):
    prop = db.query(Property).filter(Property.id == payload.property_id).first()
    if not prop:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Property not found")
    if prop.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to assign tenant to this property")

    if payload.user_id is not None:
        linked_user = db.query(User).filter(User.id == payload.user_id, User.role == "tenant").first()
        if not linked_user:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Linked tenant user account not found")

    if payload.move_out_date and payload.move_out_date < payload.move_in_date:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Move-out date cannot be before move-in date",
        )

    tenant = Tenant(
        owner_id=current_user.id,
        property_id=payload.property_id,
        user_id=payload.user_id,
        full_name=payload.full_name.strip(),
        email=payload.email.strip().lower(),
        phone=payload.phone.strip(),
        emergency_contact=payload.emergency_contact.strip() if payload.emergency_contact else None,
        move_in_date=payload.move_in_date,
        move_out_date=payload.move_out_date,
        status="active",
    )
    prop.occupancy_status = "occupied"

    db.add(tenant)
    db.commit()
    db.refresh(tenant)
    return tenant


@router.get("", response_model=list[TenantResponse])
def list_tenants(
    property_id: Optional[int] = Query(default=None),
    tenant_status: Optional[str] = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Tenant)

    if current_user.role == "owner":
        query = query.filter(Tenant.owner_id == current_user.id)
    else:
        query = query.filter(
            (Tenant.user_id == current_user.id) | (Tenant.email == current_user.email.lower())
        )

    if property_id is not None:
        query = query.filter(Tenant.property_id == property_id)
    if tenant_status:
        query = query.filter(Tenant.status == tenant_status.strip().lower())

    return query.order_by(Tenant.created_at.desc()).all()


@router.get("/{tenant_id}", response_model=TenantResponse)
def get_tenant(
    tenant_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    tenant = db.query(Tenant).filter(Tenant.id == tenant_id).first()
    if not tenant:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tenant not found")

    if current_user.role == "owner" and tenant.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to view this tenant")
    if current_user.role == "tenant" and tenant.user_id != current_user.id and tenant.email != current_user.email.lower():
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to view this tenant")

    return tenant


@router.put("/{tenant_id}", response_model=TenantResponse)
def update_tenant(
    tenant_id: int,
    payload: TenantUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_owner),
):
    tenant = db.query(Tenant).filter(Tenant.id == tenant_id).first()
    if not tenant:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tenant not found")
    if tenant.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to update this tenant")

    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        if isinstance(value, str):
            value = value.strip()
            if field == "email":
                value = value.lower()
        setattr(tenant, field, value)

    if tenant.move_out_date and tenant.move_out_date < tenant.move_in_date:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Move-out date cannot be before move-in date",
        )

    # Update property occupancy status automatically when tenant moves out or reactivates
    prop = db.query(Property).filter(Property.id == tenant.property_id).first()
    if prop:
        if tenant.status == "moved_out":
            other_active = (
                db.query(Tenant)
                .filter(Tenant.property_id == prop.id, Tenant.id != tenant.id, Tenant.status == "active")
                .first()
            )
            if not other_active:
                prop.occupancy_status = "vacant"
        elif tenant.status == "active":
            prop.occupancy_status = "occupied"

    db.commit()
    db.refresh(tenant)
    return tenant


@router.delete("/{tenant_id}")
def delete_tenant(
    tenant_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_owner),
):
    tenant = db.query(Tenant).filter(Tenant.id == tenant_id).first()
    if not tenant:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tenant not found")
    if tenant.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to remove this tenant")

    property_id = tenant.property_id
    db.delete(tenant)
    db.commit()

    other_active = (
        db.query(Tenant)
        .filter(Tenant.property_id == property_id, Tenant.status == "active")
        .first()
    )
    if not other_active:
        prop = db.query(Property).filter(Property.id == property_id).first()
        if prop:
            prop.occupancy_status = "vacant"
            db.commit()

    return {"message": "Tenant removed successfully"}
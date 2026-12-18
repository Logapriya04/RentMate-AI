from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.notification import Notification
from app.models.property import Property
from app.models.rent_payment import RentPayment
from app.models.tenant import Tenant
from app.models.user import User
from app.schemas.rent_payment import RentPaymentCreateRequest, RentPaymentResponse
from app.services.auth_service import get_current_user, require_owner

router = APIRouter(prefix="/api/rent", tags=["Rent & Payments"])


@router.post("/payments", response_model=RentPaymentResponse, status_code=status.HTTP_201_CREATED)
def record_payment(
    payload: RentPaymentCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_owner),
):
    prop = db.query(Property).filter(Property.id == payload.property_id, Property.owner_id == current_user.id).first()
    if not prop:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Property not found")

    tenant = db.query(Tenant).filter(Tenant.id == payload.tenant_id, Tenant.owner_id == current_user.id).first()
    if not tenant:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tenant not found")

    computed_status = payload.status
    if not computed_status:
        if payload.amount_paid >= payload.amount_due:
            computed_status = "paid"
        elif payload.amount_paid > 0:
            computed_status = "partial"
        else:
            computed_status = "pending"

    payment = RentPayment(
        owner_id=current_user.id,
        property_id=payload.property_id,
        tenant_id=payload.tenant_id,
        month=payload.month.strip(),
        amount_due=payload.amount_due,
        amount_paid=payload.amount_paid,
        payment_date=payload.payment_date or (date.today() if payload.amount_paid > 0 else None),
        payment_method=payload.payment_method.strip() if payload.payment_method else None,
        status=computed_status,
        notes=payload.notes.strip() if payload.notes else None,
    )
    db.add(payment)

    if tenant.user_id:
        db.add(
            Notification(
                user_id=tenant.user_id,
                title=f"Rent update for {payment.month}",
                message=f"Payment recorded: ₹{payment.amount_paid} / ₹{payment.amount_due} (Status: {payment.status}).",
                notification_type="rent",
            )
        )

    db.commit()
    db.refresh(payment)
    return payment


@router.get("/payments", response_model=list[RentPaymentResponse])
def list_payments(
    property_id: Optional[int] = Query(default=None),
    month: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(RentPayment)
    if current_user.role == "owner":
        query = query.filter(RentPayment.owner_id == current_user.id)
    else:
        tenant_ids = [
            t.id
            for t in db.query(Tenant)
            .filter((Tenant.user_id == current_user.id) | (Tenant.email == current_user.email.lower()))
            .all()
        ]
        if not tenant_ids:
            return []
        query = query.filter(RentPayment.tenant_id.in_(tenant_ids))

    if property_id is not None:
        query = query.filter(RentPayment.property_id == property_id)
    if month:
        query = query.filter(RentPayment.month == month.strip())

    return query.order_by(RentPayment.created_at.desc()).all()


@router.get("/pending", response_model=list[RentPaymentResponse])
def list_pending_rent(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(RentPayment).filter(RentPayment.status.in_(["pending", "partial", "overdue"]))
    if current_user.role == "owner":
        query = query.filter(RentPayment.owner_id == current_user.id)
    else:
        tenant_ids = [
            t.id
            for t in db.query(Tenant)
            .filter((Tenant.user_id == current_user.id) | (Tenant.email == current_user.email.lower()))
            .all()
        ]
        if not tenant_ids:
            return []
        query = query.filter(RentPayment.tenant_id.in_(tenant_ids))

    return query.order_by(RentPayment.month.desc()).all()


@router.get("/summary")
def get_rent_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(RentPayment)
    if current_user.role == "owner":
        query = query.filter(RentPayment.owner_id == current_user.id)
    else:
        tenant_ids = [
            t.id
            for t in db.query(Tenant)
            .filter((Tenant.user_id == current_user.id) | (Tenant.email == current_user.email.lower()))
            .all()
        ]
        if not tenant_ids:
            return {"total_due": 0, "total_collected": 0, "total_pending": 0, "records_count": 0}
        query = query.filter(RentPayment.tenant_id.in_(tenant_ids))

    payments = query.all()
    total_due = sum(p.amount_due for p in payments)
    total_collected = sum(p.amount_paid for p in payments)
    total_pending = max(total_due - total_collected, 0.0)

    return {
        "total_due": round(total_due, 2),
        "total_collected": round(total_collected, 2),
        "total_pending": round(total_pending, 2),
        "records_count": len(payments),
    }
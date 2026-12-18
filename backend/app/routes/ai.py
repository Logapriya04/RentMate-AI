from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.agreement import Agreement
from app.models.complaint import Complaint
from app.models.property import Property
from app.models.rent_payment import RentPayment
from app.models.tenant import Tenant
from app.models.user import User
from app.schemas.ai import AIAnalyzeRequest, AIChatRequest, AIChatResponse
from app.services.ai_service import analyze_agreement_text, generate_chat_reply
from app.services.auth_service import get_current_user

router = APIRouter(prefix="/api/ai", tags=["AI Assistant"])


@router.post("/analyze-agreement")
def analyze_agreement(
    payload: AIAnalyzeRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    agreement = db.query(Agreement).filter(Agreement.id == payload.agreement_id).first()
    if not agreement:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agreement not found")

    if current_user.role == "owner" and agreement.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized")
    if current_user.role == "tenant":
        tenant = db.query(Tenant).filter(Tenant.id == agreement.tenant_id).first()
        if not tenant or (tenant.user_id != current_user.id and tenant.email != current_user.email.lower()):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized")

    if not agreement.extracted_text:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No text could be extracted from this PDF to analyze",
        )

    analysis = analyze_agreement_text(agreement.extracted_text)
    agreement.ai_summary = analysis
    db.commit()
    db.refresh(agreement)

    return {
        "agreement_id": agreement.id,
        "title": agreement.title,
        "analysis": analysis,
    }


@router.post("/chat", response_model=AIChatResponse)
def chat_with_rentmate_ai(
    payload: AIChatRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    context_lines: list[str] = []

    if current_user.role == "owner":
        props = db.query(Property).filter(Property.owner_id == current_user.id).all()
        vacant = [p for p in props if p.occupancy_status == "vacant"]
        payments = db.query(RentPayment).filter(RentPayment.owner_id == current_user.id).all()
        pending_amt = sum(max(p.amount_due - p.amount_paid, 0) for p in payments if p.status != "paid")
        open_complaints = db.query(Complaint).filter(Complaint.owner_id == current_user.id, Complaint.status != "resolved").count()
        expected_income = sum(p.rent_amount for p in props if p.occupancy_status == "occupied")

        context_lines.append(f"Total properties: {len(props)}")
        context_lines.append(f"Vacant properties: {len(vacant)}")
        context_lines.append(f"Expected monthly rental income (occupied): ₹{expected_income}")
        context_lines.append(f"Total pending rent: ₹{pending_amt}")
        context_lines.append(f"Unresolved complaints: {open_complaints}")
    else:
        tenants = (
            db.query(Tenant)
            .filter((Tenant.user_id == current_user.id) | (Tenant.email == current_user.email.lower()))
            .all()
        )
        tenant_ids = [t.id for t in tenants]
        if tenant_ids:
            payments = db.query(RentPayment).filter(RentPayment.tenant_id.in_(tenant_ids)).all()
            pending_amt = sum(max(p.amount_due - p.amount_paid, 0) for p in payments if p.status != "paid")
            complaints = db.query(Complaint).filter(Complaint.tenant_id.in_(tenant_ids)).all()
            context_lines.append(f"Pending rent: ₹{pending_amt}")
            context_lines.append(f"Total complaints submitted: {len(complaints)}")
        else:
            context_lines.append("No active tenant rental record linked yet.")

    if payload.agreement_id is not None:
        agreement = db.query(Agreement).filter(Agreement.id == payload.agreement_id).first()
        if agreement and agreement.extracted_text:
            allowed = False
            if current_user.role == "owner" and agreement.owner_id == current_user.id:
                allowed = True
            elif current_user.role == "tenant" and agreement.tenant_id:
                tenant = db.query(Tenant).filter(Tenant.id == agreement.tenant_id).first()
                if tenant and (tenant.user_id == current_user.id or tenant.email == current_user.email.lower()):
                    allowed = True
            if allowed:
                context_lines.append(f"Agreement '{agreement.title}' text:\n{agreement.extracted_text[:6000]}")

    reply = generate_chat_reply(current_user.role, "\n".join(context_lines), payload.message)
    return AIChatResponse(reply=reply, role=current_user.role)


@router.get("/insights")
def get_rental_insights(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role == "owner":
        props = db.query(Property).filter(Property.owner_id == current_user.id).all()
        occupied = [p for p in props if p.occupancy_status == "occupied"]
        vacant = [p for p in props if p.occupancy_status == "vacant"]
        payments = db.query(RentPayment).filter(RentPayment.owner_id == current_user.id).all()
        total_collected = sum(p.amount_paid for p in payments)
        total_pending = sum(max(p.amount_due - p.amount_paid, 0) for p in payments if p.status != "paid")
        unresolved_complaints = (
            db.query(Complaint)
            .filter(Complaint.owner_id == current_user.id, Complaint.status != "resolved")
            .count()
        )
        return {
            "total_properties": len(props),
            "occupied_properties": len(occupied),
            "vacant_properties": len(vacant),
            "expected_monthly_income": round(sum(p.rent_amount for p in occupied), 2),
            "total_rent_collected": round(total_collected, 2),
            "pending_rent": round(total_pending, 2),
            "unresolved_complaints": unresolved_complaints,
        }

    tenant_ids = [
        t.id
        for t in db.query(Tenant)
        .filter((Tenant.user_id == current_user.id) | (Tenant.email == current_user.email.lower()))
        .all()
    ]
    if not tenant_ids:
        return {"pending_rent": 0, "open_complaints": 0, "agreements_count": 0}

    payments = db.query(RentPayment).filter(RentPayment.tenant_id.in_(tenant_ids)).all()
    pending = sum(max(p.amount_due - p.amount_paid, 0) for p in payments if p.status != "paid")
    open_complaints = (
        db.query(Complaint)
        .filter(Complaint.tenant_id.in_(tenant_ids), Complaint.status != "resolved")
        .count()
    )
    agreements_count = db.query(Agreement).filter(Agreement.tenant_id.in_(tenant_ids)).count()

    return {
        "pending_rent": round(pending, 2),
        "open_complaints": open_complaints,
        "agreements_count": agreements_count,
    }
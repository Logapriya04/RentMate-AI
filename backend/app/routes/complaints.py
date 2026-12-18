import os
import uuid
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.complaint import Complaint
from app.models.notification import Notification
from app.models.tenant import Tenant
from app.models.user import User
from app.schemas.complaint import ComplaintResponse, ComplaintStatusUpdateRequest
from app.services.auth_service import get_current_user, require_owner, require_tenant

router = APIRouter(prefix="/api/complaints", tags=["Complaints"])

UPLOAD_DIR = os.path.join("uploads", "complaints")
ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}


@router.post("", response_model=ComplaintResponse, status_code=status.HTTP_201_CREATED)
async def submit_complaint(
    category: str = Form(...),
    title: str = Form(...),
    description: str = Form(...),
    image: Optional[UploadFile] = File(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_tenant),
):
    tenant = (
        db.query(Tenant)
        .filter((Tenant.user_id == current_user.id) | (Tenant.email == current_user.email.lower()))
        .order_by(Tenant.created_at.desc())
        .first()
    )
    if not tenant:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No active rental record found for this tenant account",
        )

    image_url = None
    if image and image.filename:
        ext = os.path.splitext(image.filename)[1].lower()
        if ext not in ALLOWED_IMAGE_EXTENSIONS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only JPG, JPEG, PNG, and WEBP images are allowed",
            )
        os.makedirs(UPLOAD_DIR, exist_ok=True)
        filename = f"{tenant.id}_{uuid.uuid4().hex}{ext}"
        file_path = os.path.join(UPLOAD_DIR, filename)
        with open(file_path, "wb") as f:
            f.write(await image.read())
        image_url = f"/uploads/complaints/{filename}"

    complaint = Complaint(
        owner_id=tenant.owner_id,
        property_id=tenant.property_id,
        tenant_id=tenant.id,
        category=category.strip(),
        title=title.strip(),
        description=description.strip(),
        image_url=image_url,
        status="open",
    )
    db.add(complaint)

    db.add(
        Notification(
            user_id=tenant.owner_id,
            title=f"New complaint: {complaint.title}",
            message=f"{tenant.full_name} reported a {complaint.category} issue.",
            notification_type="complaint",
        )
    )

    db.commit()
    db.refresh(complaint)
    return complaint


@router.get("", response_model=list[ComplaintResponse])
def list_complaints(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Complaint)
    if current_user.role == "owner":
        query = query.filter(Complaint.owner_id == current_user.id)
    else:
        tenant_ids = [
            t.id
            for t in db.query(Tenant)
            .filter((Tenant.user_id == current_user.id) | (Tenant.email == current_user.email.lower()))
            .all()
        ]
        if not tenant_ids:
            return []
        query = query.filter(Complaint.tenant_id.in_(tenant_ids))

    return query.order_by(Complaint.created_at.desc()).all()


@router.get("/{complaint_id}", response_model=ComplaintResponse)
def get_complaint(
    complaint_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    complaint = db.query(Complaint).filter(Complaint.id == complaint_id).first()
    if not complaint:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Complaint not found")

    if current_user.role == "owner" and complaint.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized")
    if current_user.role == "tenant":
        tenant = db.query(Tenant).filter(Tenant.id == complaint.tenant_id).first()
        if not tenant or (tenant.user_id != current_user.id and tenant.email != current_user.email.lower()):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized")

    return complaint


@router.put("/{complaint_id}/status", response_model=ComplaintResponse)
def update_complaint_status(
    complaint_id: int,
    payload: ComplaintStatusUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_owner),
):
    complaint = db.query(Complaint).filter(Complaint.id == complaint_id).first()
    if not complaint:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Complaint not found")
    if complaint.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized")

    complaint.status = payload.status
    if payload.owner_response is not None:
        complaint.owner_response = payload.owner_response.strip()

    tenant = db.query(Tenant).filter(Tenant.id == complaint.tenant_id).first()
    if tenant and tenant.user_id:
        db.add(
            Notification(
                user_id=tenant.user_id,
                title=f"Complaint updated: {complaint.title}",
                message=f"Status is now '{complaint.status}'.",
                notification_type="complaint",
            )
        )

    db.commit()
    db.refresh(complaint)
    return complaint
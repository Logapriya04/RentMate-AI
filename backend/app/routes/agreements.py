import os
import uuid
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.agreement import Agreement
from app.models.property import Property
from app.models.tenant import Tenant
from app.models.user import User
from app.schemas.agreement import AgreementResponse
from app.services.auth_service import get_current_user, require_owner
from app.services.pdf_service import extract_text_from_pdf

router = APIRouter(prefix="/api/agreements", tags=["Agreements"])

UPLOAD_DIR = os.path.join("uploads", "agreements")
MAX_PDF_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB


def _can_access_agreement(user: User, agreement: Agreement, db: Session) -> bool:
    if user.role == "owner":
        return agreement.owner_id == user.id
    if agreement.tenant_id is not None:
        tenant = db.query(Tenant).filter(Tenant.id == agreement.tenant_id).first()
        if tenant and (tenant.user_id == user.id or tenant.email == user.email.lower()):
            return True
    return False


@router.post("/upload", response_model=AgreementResponse, status_code=status.HTTP_201_CREATED)
async def upload_agreement(
    property_id: int = Form(...),
    title: str = Form(...),
    tenant_id: Optional[int] = Form(default=None),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_owner),
):
    prop = db.query(Property).filter(Property.id == property_id).first()
    if not prop:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Property not found")
    if prop.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized for this property")

    if tenant_id is not None:
        tenant = db.query(Tenant).filter(Tenant.id == tenant_id, Tenant.owner_id == current_user.id).first()
        if not tenant:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tenant not found")

    original_name = file.filename or "agreement.pdf"
    if not original_name.lower().endswith(".pdf"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only PDF files are allowed")

    content = await file.read()
    if len(content) == 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded PDF file is empty")
    if len(content) > MAX_PDF_SIZE_BYTES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="PDF file size exceeds 10 MB limit")

    os.makedirs(UPLOAD_DIR, exist_ok=True)
    stored_name = f"{property_id}_{uuid.uuid4().hex}.pdf"
    file_path = os.path.join(UPLOAD_DIR, stored_name)

    with open(file_path, "wb") as f:
        f.write(content)

    try:
        extracted_text = extract_text_from_pdf(file_path)
    except Exception as exc:
        if os.path.exists(file_path):
            os.remove(file_path)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Could not read PDF file: {str(exc)}",
        )

    agreement = Agreement(
        owner_id=current_user.id,
        property_id=property_id,
        tenant_id=tenant_id,
        title=title.strip(),
        file_name=original_name,
        file_path=file_path,
        extracted_text=extracted_text if extracted_text else None,
    )
    db.add(agreement)
    db.commit()
    db.refresh(agreement)
    return agreement


@router.get("", response_model=list[AgreementResponse])
def list_agreements(
    property_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Agreement)
    if current_user.role == "owner":
        query = query.filter(Agreement.owner_id == current_user.id)
    else:
        tenant_ids = [
            t.id
            for t in db.query(Tenant)
            .filter((Tenant.user_id == current_user.id) | (Tenant.email == current_user.email.lower()))
            .all()
        ]
        if not tenant_ids:
            return []
        query = query.filter(Agreement.tenant_id.in_(tenant_ids))

    if property_id is not None:
        query = query.filter(Agreement.property_id == property_id)

    return query.order_by(Agreement.created_at.desc()).all()


@router.get("/{agreement_id}", response_model=AgreementResponse)
def get_agreement(
    agreement_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    agreement = db.query(Agreement).filter(Agreement.id == agreement_id).first()
    if not agreement:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agreement not found")
    if not _can_access_agreement(current_user, agreement, db):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to view this agreement")
    return agreement


@router.get("/{agreement_id}/download")
def download_agreement(
    agreement_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    agreement = db.query(Agreement).filter(Agreement.id == agreement_id).first()
    if not agreement:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agreement not found")
    if not _can_access_agreement(current_user, agreement, db):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to download this agreement")
    if not os.path.exists(agreement.file_path):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agreement file not found on server")

    return FileResponse(
        path=agreement.file_path,
        media_type="application/pdf",
        filename=agreement.file_name,
    )
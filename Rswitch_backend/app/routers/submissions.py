from datetime import datetime
from typing import Optional
from uuid import uuid4

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlmodel import Session, select

from app.core.security import get_current_user
from app.db import get_session
from app.models.enums import SubmissionResult
from app.models.integration import Integration
from app.models.submission import Submission
from app.models.template import IngestionTemplate, TemplateColumn
from app.models.user import User
from app.services.ingestion import UnsupportedFormat, read_rows, validate_rows
from app.storage import put_file

router = APIRouter(prefix="/submissions", tags=["submissions"])


@router.get("", response_model=list[Submission])
def list_submissions(
    participant_id: Optional[int] = None,
    session: Session = Depends(get_session),
    _: User = Depends(get_current_user),
):
    query = select(Submission).order_by(Submission.uploaded_at.desc())
    if participant_id is not None:
        query = query.where(Submission.participant_id == participant_id)
    return session.exec(query).all()


@router.post("/upload", response_model=Submission)
async def upload_submission(
    participant_id: int = Form(...),
    period: str = Form(...),
    file: UploadFile = File(...),
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    template = session.exec(
        select(IngestionTemplate)
        .where(IngestionTemplate.participant_id == participant_id)
        .order_by(IngestionTemplate.version.desc())
    ).first()
    if not template:
        raise HTTPException(status_code=400, detail="No ingestion template configured for this participant")
    columns = session.exec(
        select(TemplateColumn).where(TemplateColumn.template_id == template.id).order_by(TemplateColumn.position)
    ).all()

    data = await file.read()
    try:
        rows = read_rows(file.filename, data)
    except UnsupportedFormat as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    errors = validate_rows(rows, columns)
    result = SubmissionResult.failed if errors else SubmissionResult.passed

    storage_key = f"submissions/{participant_id}/{uuid4()}-{file.filename}"
    put_file(storage_key, data, file.content_type or "application/octet-stream")

    submission = Submission(
        participant_id=participant_id,
        template_id=template.id,
        period=period,
        filename=file.filename,
        storage_key=storage_key,
        uploaded_by=current_user.full_name or current_user.email,
        result=result,
        error_count=len(errors),
        errors=errors,
    )
    session.add(submission)

    if result == SubmissionResult.passed:
        integration = session.exec(
            select(Integration).where(Integration.participant_id == participant_id)
        ).first()
        if integration:
            integration.last_submission_at = datetime.utcnow()
            session.add(integration)

    session.commit()
    session.refresh(submission)
    return submission

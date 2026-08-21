from datetime import datetime
from typing import Optional
from uuid import uuid4

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import StreamingResponse
from sqlmodel import Session, select

from app.core.permissions import require_own_participant, require_participant_upload, scope_participant_id
from app.core.security import get_current_user
from app.db import get_session
from app.models.enums import SubmissionResult
from app.models.integration import Integration
from app.models.submission import Submission
from app.models.template import IngestionTemplate, TemplateColumn
from app.models.user import User
from app.services.ingestion import UnsupportedFormat, read_rows, summarize_rows, validate_rows
from app.storage import get_file, put_file

router = APIRouter(prefix="/submissions", tags=["submissions"])


@router.get("", response_model=list[Submission])
def list_submissions(
    participant_id: Optional[int] = None,
    session: Session = Depends(get_session),
    scope: Optional[int] = Depends(scope_participant_id),
):
    query = select(Submission).order_by(Submission.uploaded_at.desc())
    effective_participant_id = scope if scope is not None else participant_id
    if effective_participant_id is not None:
        query = query.where(Submission.participant_id == effective_participant_id)
    return session.exec(query).all()


@router.get("/{submission_id}/download")
def download_submission(
    submission_id: int,
    session: Session = Depends(get_session),
    scope: Optional[int] = Depends(scope_participant_id),
):
    """Streams the exact file that was ingested, straight from MinIO — the
    same object the validation pipeline read at upload time."""
    submission = session.get(Submission, submission_id)
    if not submission:
        raise HTTPException(status_code=404, detail="Submission not found")
    require_own_participant(submission.participant_id, scope)
    data = get_file(submission.storage_key)
    return StreamingResponse(
        iter([data]),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{submission.filename}"'},
    )


@router.post("/upload", response_model=Submission)
async def upload_submission(
    participant_id: int = Form(...),
    period: str = Form(...),
    file: UploadFile = File(...),
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    require_participant_upload(participant_id, current_user)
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
    row_count, numeric_totals = summarize_rows(rows, columns) if not errors else (0, {})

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
        row_count=row_count,
        numeric_totals=numeric_totals,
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

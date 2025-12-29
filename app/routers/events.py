"""Events API router."""

import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy import update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import CurrentProject
from app.db import get_db
from app.fingerprinting import process_event
from app.models import Event, Issue, IssueStatus
from app.rate_limit import check_rate_limit
from app.schemas import EventPayload, EventResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1", tags=["events"])


@router.post(
    "/events",
    response_model=EventResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Ingest Error Event",
    description="Receive and store an error event from a client application.",
)
async def ingest_event(
    request: Request,
    payload: EventPayload,
    project: CurrentProject,
    db: AsyncSession = Depends(get_db),
) -> EventResponse:
    """
    Ingest an error event.
    
    The event is:
    1. Fingerprinted for grouping
    2. Associated with an existing or new issue
    3. Stored with full payload
    
    Rate limiting is applied per project.
    """
    # Check rate limit
    await check_rate_limit(request, project.project_key)

    # Process event for fingerprinting
    fingerprint, title, normalized_stack = process_event(payload)
    now = datetime.now(timezone.utc)

    # Upsert issue using ON CONFLICT
    issue_insert = insert(Issue).values(
        project_id=project.id,
        fingerprint=fingerprint,
        title=title,
        level=payload.level,
        first_seen=now,
        last_seen=now,
        count=1,
        status=IssueStatus.OPEN,
    )

    issue_upsert = issue_insert.on_conflict_do_update(
        constraint="uq_project_fingerprint",
        set_={
            "last_seen": now,
            "count": Issue.count + 1,
            # Don't update title/level - keep original
        },
    ).returning(Issue.id, Issue.count)

    result = await db.execute(issue_upsert)
    issue_row = result.fetchone()

    if issue_row is None:
        raise RuntimeError("Failed to upsert issue")

    issue_id = issue_row.id
    issue_count = issue_row.count
    is_new_issue = issue_count == 1

    # If issue was resolved, re-open it on new event
    if not is_new_issue:
        await db.execute(
            update(Issue)
            .where(Issue.id == issue_id, Issue.status == IssueStatus.RESOLVED)
            .values(status=IssueStatus.OPEN)
        )

    # Create event record
    event = Event(
        issue_id=issue_id,
        received_at=now,
        client_timestamp=payload.timestamp,
        payload_json=payload.model_dump(mode="json"),
        normalized_stack=normalized_stack,
    )
    db.add(event)
    await db.flush()

    logger.info(
        "Event ingested",
        extra={
            "event_id": event.id,
            "issue_id": issue_id,
            "project_key": project.project_key,
            "fingerprint": fingerprint[:16],
            "is_new_issue": is_new_issue,
        },
    )

    return EventResponse(
        event_id=event.id,
        issue_id=issue_id,
        is_new_issue=is_new_issue,
    )



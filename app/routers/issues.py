"""Issues API router."""

import logging
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import CurrentProject
from app.db import get_db
from app.models import Event, Issue, IssueStatus
from app.schemas import (
    EventDetail,
    EventList,
    IssueBase,
    IssueDetail,
    IssueList,
    IssueUpdate,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1", tags=["issues"])


@router.get(
    "/issues",
    response_model=IssueList,
    summary="List Issues",
    description="Get paginated list of issues for the authenticated project.",
)
async def list_issues(
    project: CurrentProject,
    db: AsyncSession = Depends(get_db),
    page: int = Query(default=1, ge=1, description="Page number"),
    page_size: int = Query(default=20, ge=1, le=100, description="Items per page"),
    status_filter: IssueStatus | None = Query(
        default=None, alias="status", description="Filter by status"
    ),
    sort_by: Literal["last_seen", "first_seen", "count"] = Query(
        default="last_seen", description="Sort field"
    ),
    sort_order: Literal["asc", "desc"] = Query(
        default="desc", description="Sort order"
    ),
) -> IssueList:
    """
    List issues with pagination and filtering.
    """
    # Base query
    query = select(Issue).where(Issue.project_id == project.id)
    count_query = select(func.count(Issue.id)).where(Issue.project_id == project.id)

    # Apply status filter
    if status_filter:
        query = query.where(Issue.status == status_filter)
        count_query = count_query.where(Issue.status == status_filter)

    # Get total count
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    # Apply sorting
    sort_column = getattr(Issue, sort_by)
    if sort_order == "desc":
        sort_column = sort_column.desc()
    else:
        sort_column = sort_column.asc()
    query = query.order_by(sort_column)

    # Apply pagination
    offset = (page - 1) * page_size
    query = query.offset(offset).limit(page_size)

    # Execute query
    result = await db.execute(query)
    issues = result.scalars().all()

    return IssueList(
        items=[IssueBase.model_validate(issue) for issue in issues],
        total=total,
        page=page,
        page_size=page_size,
        has_more=(offset + len(issues)) < total,
    )


@router.get(
    "/issues/{issue_id}",
    response_model=IssueDetail,
    summary="Get Issue Details",
    description="Get detailed information about a specific issue.",
)
async def get_issue(
    issue_id: int,
    project: CurrentProject,
    db: AsyncSession = Depends(get_db),
) -> IssueDetail:
    """
    Get issue details by ID.
    """
    result = await db.execute(
        select(Issue).where(Issue.id == issue_id, Issue.project_id == project.id)
    )
    issue = result.scalar_one_or_none()

    if issue is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Issue {issue_id} not found",
        )

    return IssueDetail.model_validate(issue)


@router.patch(
    "/issues/{issue_id}",
    response_model=IssueDetail,
    summary="Update Issue",
    description="Update issue status (open, ignored, resolved).",
)
async def update_issue(
    issue_id: int,
    update_data: IssueUpdate,
    project: CurrentProject,
    db: AsyncSession = Depends(get_db),
) -> IssueDetail:
    """
    Update issue status.
    """
    result = await db.execute(
        select(Issue).where(Issue.id == issue_id, Issue.project_id == project.id)
    )
    issue = result.scalar_one_or_none()

    if issue is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Issue {issue_id} not found",
        )

    issue.status = update_data.status
    await db.flush()

    logger.info(
        "Issue updated",
        extra={
            "issue_id": issue_id,
            "project_key": project.project_key,
            "new_status": update_data.status,
        },
    )

    return IssueDetail.model_validate(issue)


@router.get(
    "/issues/{issue_id}/events",
    response_model=EventList,
    summary="List Issue Events",
    description="Get paginated list of events for a specific issue.",
)
async def list_issue_events(
    issue_id: int,
    project: CurrentProject,
    db: AsyncSession = Depends(get_db),
    page: int = Query(default=1, ge=1, description="Page number"),
    page_size: int = Query(default=20, ge=1, le=100, description="Items per page"),
) -> EventList:
    """
    List events for an issue with pagination.
    """
    # Verify issue exists and belongs to project
    issue_result = await db.execute(
        select(Issue.id).where(Issue.id == issue_id, Issue.project_id == project.id)
    )
    if issue_result.scalar_one_or_none() is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Issue {issue_id} not found",
        )

    # Get total count
    count_result = await db.execute(
        select(func.count(Event.id)).where(Event.issue_id == issue_id)
    )
    total = count_result.scalar() or 0

    # Get events with pagination
    offset = (page - 1) * page_size
    events_result = await db.execute(
        select(Event)
        .where(Event.issue_id == issue_id)
        .order_by(Event.received_at.desc())
        .offset(offset)
        .limit(page_size)
    )
    events = events_result.scalars().all()

    return EventList(
        items=[EventDetail.model_validate(event) for event in events],
        total=total,
        page=page,
        page_size=page_size,
        has_more=(offset + len(events)) < total,
    )



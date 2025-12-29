"""Authentication utilities for project-based API access."""

import hashlib
import hmac
from typing import Annotated

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db
from app.models import Project


def hash_secret(secret: str) -> str:
    """
    Hash a project secret using SHA-256.
    
    We use SHA-256 for API keys as they are:
    - High entropy (not user-chosen passwords)
    - Need fast verification for every request
    - Don't benefit from bcrypt's slow hashing
    """
    return hashlib.sha256(secret.encode()).hexdigest()


def verify_secret(secret: str, stored_hash: str) -> bool:
    """
    Verify a secret against its stored hash using constant-time comparison.
    """
    computed_hash = hash_secret(secret)
    return hmac.compare_digest(computed_hash, stored_hash)


async def get_current_project(
    x_project_key: Annotated[str | None, Header(alias="X-Project-Key")] = None,
    authorization: Annotated[str | None, Header()] = None,
    db: AsyncSession = Depends(get_db),
) -> Project:
    """
    Authenticate request and return the associated project.
    
    Authentication requires:
    - X-Project-Key header with the project's public key
    - Authorization header with Bearer token (project secret)
    """
    # Validate headers are present
    if not x_project_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing X-Project-Key header",
        )

    if not authorization:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing Authorization header",
        )

    # Parse Bearer token
    if not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Authorization header format - expected 'Bearer <token>'",
        )

    secret = authorization[7:]  # Remove "Bearer " prefix

    if not secret:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Empty Bearer token",
        )

    # Look up project
    result = await db.execute(
        select(Project).where(Project.project_key == x_project_key)
    )
    project = result.scalar_one_or_none()

    if project is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid project key",
        )

    # Verify secret
    if not verify_secret(secret, project.project_secret_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid project secret",
        )

    return project


# Type alias for dependency injection
CurrentProject = Annotated[Project, Depends(get_current_project)]



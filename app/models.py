"""SQLAlchemy ORM models."""

from datetime import datetime
from enum import Enum as PyEnum

from sqlalchemy import (
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    """Base class for all ORM models."""

    pass


class IssueLevel(str, PyEnum):
    """Issue severity level."""

    ERROR = "error"
    FATAL = "fatal"
    WARN = "warn"


class IssueStatus(str, PyEnum):
    """Issue status."""

    OPEN = "open"
    IGNORED = "ignored"
    RESOLVED = "resolved"


class Project(Base):
    """Project model - represents a client application."""

    __tablename__ = "projects"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    project_key: Mapped[str] = mapped_column(
        String(64), unique=True, nullable=False, index=True
    )
    project_secret_hash: Mapped[str] = mapped_column(String(128), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # Relationships
    issues: Mapped[list["Issue"]] = relationship(
        "Issue", back_populates="project", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Project(id={self.id}, key={self.project_key}, name={self.name})>"


class Issue(Base):
    """Issue model - represents a grouped set of similar errors."""

    __tablename__ = "issues"
    __table_args__ = (
        UniqueConstraint("project_id", "fingerprint", name="uq_project_fingerprint"),
        Index("ix_issues_project_fingerprint", "project_id", "fingerprint"),
        Index("ix_issues_project_status", "project_id", "status"),
        Index("ix_issues_last_seen", "last_seen"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    project_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    fingerprint: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    level: Mapped[IssueLevel] = mapped_column(
        Enum(
            IssueLevel,
            name="issue_level",
            native_enum=True,
            values_callable=lambda x: [e.value for e in x],
        ),
        nullable=False,
        default=IssueLevel.ERROR,
    )
    first_seen: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    last_seen: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    count: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    status: Mapped[IssueStatus] = mapped_column(
        Enum(
            IssueStatus,
            name="issue_status",
            native_enum=True,
            values_callable=lambda x: [e.value for e in x],
        ),
        nullable=False,
        default=IssueStatus.OPEN,
    )

    # Relationships
    project: Mapped["Project"] = relationship("Project", back_populates="issues")
    events: Mapped[list["Event"]] = relationship(
        "Event", back_populates="issue", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Issue(id={self.id}, fingerprint={self.fingerprint[:8]}..., count={self.count})>"


class Event(Base):
    """Event model - represents a single error occurrence."""

    __tablename__ = "events"
    __table_args__ = (
        Index("ix_events_issue_received", "issue_id", "received_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    issue_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("issues.id", ondelete="CASCADE"), nullable=False
    )
    received_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    client_timestamp: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    payload_json: Mapped[dict] = mapped_column(JSONB, nullable=False)
    normalized_stack: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Relationships
    issue: Mapped["Issue"] = relationship("Issue", back_populates="events")

    def __repr__(self) -> str:
        return f"<Event(id={self.id}, issue_id={self.issue_id}, received_at={self.received_at})>"



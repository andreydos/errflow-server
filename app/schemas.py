"""Pydantic schemas for API request/response validation."""

from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.models import IssueLevel, IssueStatus


# --------------------------------------------------------------------------
# Event Schemas
# --------------------------------------------------------------------------


class StackFrame(BaseModel):
    """Single stack frame from error (structured format)."""

    filename: str | None = None
    function: str | None = Field(default=None, alias="function")
    lineno: int | None = None
    colno: int | None = None
    in_app: bool | None = None

    model_config = ConfigDict(populate_by_name=True)


class Breadcrumb(BaseModel):
    """Breadcrumb for tracking user actions before error."""

    type: str | None = None
    category: str | None = None
    message: str | None = None
    data: dict[str, Any] | None = None
    timestamp: datetime | None = None
    level: str | None = None

    model_config = ConfigDict(extra="allow")


class UserInfo(BaseModel):
    """User information."""

    id: str | None = None
    email: str | None = None
    username: str | None = None
    ip_address: str | None = None

    model_config = ConfigDict(extra="allow")


class RequestInfo(BaseModel):
    """HTTP request information."""

    url: str | None = None
    method: str | None = None
    headers: dict[str, str] | None = None
    query_string: str | None = None
    data: dict[str, Any] | None = None

    model_config = ConfigDict(extra="allow")


class ExceptionInfo(BaseModel):
    """Exception information from client.
    
    Accepts stack in multiple formats for compatibility:
    - string: raw JS Error.stack (most common from errflow-js)
    - list of strings: joined with newlines
    - list of StackFrame objects: converted to string representation
    """

    name: str = Field(default="Error", description="Exception type name")
    message: str = Field(default="", description="Exception message")
    stack: str = Field(default="", description="Stack trace as string")

    @field_validator("stack", mode="before")
    @classmethod
    def normalize_stack(cls, v: Any) -> str:
        """Normalize stack to string format."""
        if v is None:
            return ""
        if isinstance(v, str):
            return v
        if isinstance(v, list):
            if not v:
                return ""
            # Check if it's a list of strings
            if all(isinstance(item, str) for item in v):
                return "\n".join(v)
            # Check if it's a list of dicts (StackFrame-like objects)
            if all(isinstance(item, dict) for item in v):
                lines = []
                for frame in v:
                    func = frame.get("function") or frame.get("func") or "(anonymous)"
                    filename = frame.get("filename") or frame.get("file") or "(unknown)"
                    lineno = frame.get("lineno") or frame.get("line") or ""
                    colno = frame.get("colno") or frame.get("column") or ""
                    if lineno and colno:
                        lines.append(f"    at {func} ({filename}:{lineno}:{colno})")
                    elif lineno:
                        lines.append(f"    at {func} ({filename}:{lineno})")
                    else:
                        lines.append(f"    at {func} ({filename})")
                return "\n".join(lines)
            # Mixed list - convert each item to string
            return "\n".join(str(item) for item in v)
        return str(v)


class EventPayload(BaseModel):
    """Incoming event payload from errflow-js client.
    
    Flexible schema that accepts various formats from JS clients.
    """

    exception: ExceptionInfo = Field(..., description="Exception details")
    level: IssueLevel = Field(default=IssueLevel.ERROR, description="Severity level")
    timestamp: datetime | None = Field(default=None, description="Client-side timestamp")
    
    # Request context
    url: str | None = Field(default=None, description="Page URL where error occurred")
    user_agent: str | None = Field(default=None, description="Browser user agent")
    request: RequestInfo | None = Field(default=None, description="HTTP request info")
    
    # User context
    user: UserInfo | None = Field(default=None, description="User information")
    
    # Breadcrumbs
    breadcrumbs: list[Breadcrumb] = Field(default_factory=list, description="Breadcrumb trail")
    
    # Tags and extra data
    tags: dict[str, Any] = Field(default_factory=dict, description="Custom tags")
    extra: dict[str, Any] = Field(default_factory=dict, description="Extra context")
    
    # Release info
    release: str | None = Field(default=None, description="Application release version")
    environment: str | None = Field(default=None, description="Environment name")

    model_config = ConfigDict(extra="allow")

    @field_validator("timestamp", mode="before")
    @classmethod
    def parse_timestamp(cls, v: Any) -> datetime | None:
        """Parse timestamp from various formats."""
        if v is None or v == "":
            return None
        if isinstance(v, datetime):
            return v
        if isinstance(v, str):
            # Try ISO format
            try:
                # Handle ISO strings with or without timezone
                if v.endswith("Z"):
                    v = v[:-1] + "+00:00"
                return datetime.fromisoformat(v)
            except ValueError:
                pass
            # Try parsing as Unix timestamp string
            try:
                ts = float(v)
                return datetime.fromtimestamp(ts, tz=timezone.utc)
            except ValueError:
                pass
        if isinstance(v, (int, float)):
            # Unix timestamp (seconds or milliseconds)
            if v > 1e12:  # Milliseconds
                v = v / 1000
            return datetime.fromtimestamp(v, tz=timezone.utc)
        return None

    @field_validator("level", mode="before")
    @classmethod
    def parse_level(cls, v: Any) -> IssueLevel:
        """Parse level from string or enum."""
        if v is None or v == "":
            return IssueLevel.ERROR
        if isinstance(v, IssueLevel):
            return v
        if isinstance(v, str):
            v_lower = v.lower()
            if v_lower in ("error", "fatal", "warn", "warning"):
                if v_lower == "warning":
                    return IssueLevel.WARN
                return IssueLevel(v_lower) if v_lower != "fatal" else IssueLevel.FATAL
        return IssueLevel.ERROR

    @field_validator("tags", mode="before")
    @classmethod
    def parse_tags(cls, v: Any) -> dict[str, Any]:
        """Ensure tags is a dict."""
        if v is None:
            return {}
        if isinstance(v, dict):
            return v
        return {}

    @field_validator("breadcrumbs", mode="before")
    @classmethod
    def parse_breadcrumbs(cls, v: Any) -> list[dict[str, Any]]:
        """Ensure breadcrumbs is a list."""
        if v is None:
            return []
        if isinstance(v, list):
            return v
        return []

    @model_validator(mode="after")
    def set_defaults(self) -> "EventPayload":
        """Set default timestamp if not provided."""
        # Note: We don't set server time here - that's done in the endpoint
        # to keep the schema pure
        return self


class EventResponse(BaseModel):
    """Response after successfully ingesting an event."""

    event_id: int = Field(..., description="Created event ID")
    issue_id: int = Field(..., description="Associated issue ID")
    is_new_issue: bool = Field(..., description="Whether this created a new issue")


class EventDetail(BaseModel):
    """Detailed event information."""

    id: int
    issue_id: int
    received_at: datetime
    client_timestamp: datetime | None
    payload_json: dict[str, Any]
    normalized_stack: str | None

    model_config = ConfigDict(from_attributes=True)


# --------------------------------------------------------------------------
# Issue Schemas
# --------------------------------------------------------------------------


class IssueBase(BaseModel):
    """Base issue schema."""

    id: int
    fingerprint: str
    title: str
    level: IssueLevel
    first_seen: datetime
    last_seen: datetime
    count: int
    status: IssueStatus

    model_config = ConfigDict(from_attributes=True)


class IssueList(BaseModel):
    """Paginated list of issues."""

    items: list[IssueBase]
    total: int
    page: int
    page_size: int
    has_more: bool


class IssueDetail(IssueBase):
    """Detailed issue with recent events."""

    project_id: int


class IssueUpdate(BaseModel):
    """Schema for updating issue status."""

    status: IssueStatus = Field(..., description="New issue status")


class EventList(BaseModel):
    """Paginated list of events for an issue."""

    items: list[EventDetail]
    total: int
    page: int
    page_size: int
    has_more: bool


# --------------------------------------------------------------------------
# Health Check Schemas
# --------------------------------------------------------------------------


class HealthResponse(BaseModel):
    """Health check response."""

    status: str = Field(default="ok", description="Service status")
    database: str = Field(default="ok", description="Database connection status")
    version: str = Field(default="1.0.0", description="API version")


# --------------------------------------------------------------------------
# Error Schemas
# --------------------------------------------------------------------------


class ErrorResponse(BaseModel):
    """Standard error response."""

    error: str = Field(..., description="Error type")
    message: str = Field(..., description="Human-readable error message")
    request_id: str | None = Field(default=None, description="Request ID for tracing")

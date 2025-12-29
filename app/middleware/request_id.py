"""Request ID middleware for request tracing."""

import uuid
from contextvars import ContextVar

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

# Context variable to store request ID
request_id_ctx: ContextVar[str | None] = ContextVar("request_id", default=None)

# Header name for request ID
REQUEST_ID_HEADER = "X-Request-ID"


def get_request_id() -> str | None:
    """Get the current request ID from context."""
    return request_id_ctx.get()


class RequestIDMiddleware(BaseHTTPMiddleware):
    """
    Middleware that assigns a unique ID to each request.
    
    The request ID is:
    - Generated as a UUID4 if not provided in headers
    - Stored in request state and context variable
    - Added to response headers
    """

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        # Get or generate request ID
        request_id = request.headers.get(REQUEST_ID_HEADER)
        if not request_id:
            request_id = str(uuid.uuid4())

        # Store in context variable and request state
        token = request_id_ctx.set(request_id)
        request.state.request_id = request_id

        try:
            response = await call_next(request)
            # Add request ID to response headers
            response.headers[REQUEST_ID_HEADER] = request_id

            # Add rate limit headers if available
            if hasattr(request.state, "rate_limit_limit"):
                response.headers["X-RateLimit-Limit"] = str(
                    request.state.rate_limit_limit
                )
                response.headers["X-RateLimit-Remaining"] = str(
                    request.state.rate_limit_remaining
                )
                response.headers["X-RateLimit-Reset"] = str(
                    request.state.rate_limit_window
                )

            return response
        finally:
            request_id_ctx.reset(token)



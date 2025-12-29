"""Error fingerprinting for grouping similar errors into issues."""

import hashlib
import re

from app.schemas import EventPayload

# Maximum stack lines to consider for fingerprinting
MAX_STACK_LINES = 25

# Maximum title length
MAX_TITLE_LENGTH = 200

# Regex patterns for normalizing stack traces
PATTERNS = {
    # Line and column numbers: :123:45 or :123
    "line_col": re.compile(r":\d+(?::\d+)?(?=\)?$|\s|$)"),
    # Webpack/bundler hashes: .abc123de. or -abc123de
    "bundle_hash": re.compile(r"[.\-_][a-f0-9]{8,}(?=[.\-_]|\.\w+$)"),
    # Query strings: ?foo=bar&baz=qux
    "query_string": re.compile(r"\?[^)\s]*"),
    # Source map references
    "sourcemap": re.compile(r"\.map$"),
    # Common build paths that add noise
    "build_path": re.compile(r"/node_modules/|/dist/|/build/|/\.next/|/chunks/"),
    # Anonymous function names
    "anonymous": re.compile(r"<anonymous>|Object\.<anonymous>|Module\.<anonymous>"),
    # Numeric IDs in paths
    "numeric_ids": re.compile(r"/\d+/"),
}


def normalize_stack_line(line: str) -> str:
    """
    Normalize a single stack trace line for fingerprinting.
    
    Removes:
    - Line and column numbers
    - Bundle hashes
    - Query strings
    - Leading whitespace
    """
    # Strip whitespace
    line = line.strip()
    
    # Skip empty lines or non-stack lines
    if not line or not (line.startswith("at ") or "@" in line or line.startswith("Error")):
        # Keep the line but normalize it
        pass
    
    # Apply all normalization patterns
    line = PATTERNS["line_col"].sub("", line)
    line = PATTERNS["bundle_hash"].sub("", line)
    line = PATTERNS["query_string"].sub("", line)
    line = PATTERNS["anonymous"].sub("(anonymous)", line)
    line = PATTERNS["numeric_ids"].sub("/<id>/", line)
    
    return line.strip()


def normalize_stack(stack: str) -> str:
    """
    Normalize stack trace string for fingerprinting.
    
    Returns first MAX_STACK_LINES non-empty normalized lines.
    """
    if not stack:
        return ""
    
    lines = stack.split("\n")
    normalized_lines = []
    
    for line in lines:
        if len(normalized_lines) >= MAX_STACK_LINES:
            break
        
        normalized = normalize_stack_line(line)
        if normalized:
            normalized_lines.append(normalized)
    
    return "\n".join(normalized_lines)


def compute_fingerprint(
    exception_name: str,
    exception_message: str,
    normalized_stack: str,
) -> str:
    """
    Compute SHA-256 fingerprint for error grouping.
    
    The fingerprint is based on:
    - Exception type name
    - Exception message (normalized)
    - Normalized stack trace
    """
    # Normalize message - remove dynamic parts
    message = exception_message or ""
    # Remove numbers that might be IDs or timestamps
    message = re.sub(r"\b\d{4,}\b", "<NUM>", message)
    # Remove UUIDs
    message = re.sub(
        r"[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}",
        "<UUID>",
        message,
        flags=re.IGNORECASE,
    )
    # Remove URLs
    message = re.sub(r"https?://\S+", "<URL>", message)

    # Combine components
    fingerprint_input = f"{exception_name}:{message}:{normalized_stack}"

    # Compute SHA-256 hash
    return hashlib.sha256(fingerprint_input.encode("utf-8")).hexdigest()


def generate_title(exception_name: str, exception_message: str) -> str:
    """
    Generate issue title from exception details.
    
    Format: "ExceptionName: message" truncated to MAX_TITLE_LENGTH chars.
    """
    title = f"{exception_name}: {exception_message}" if exception_message else exception_name

    if len(title) > MAX_TITLE_LENGTH:
        title = title[: MAX_TITLE_LENGTH - 3] + "..."

    return title


def process_event(payload: EventPayload) -> tuple[str, str, str]:
    """
    Process event payload and extract fingerprint, title, and normalized stack.
    
    Returns:
        Tuple of (fingerprint, title, normalized_stack)
    """
    exception = payload.exception
    
    # Stack is now a string (normalized in schema validator)
    normalized_stack = normalize_stack(exception.stack)
    
    fingerprint = compute_fingerprint(
        exception.name,
        exception.message,
        normalized_stack,
    )
    title = generate_title(exception.name, exception.message)

    return fingerprint, title, normalized_stack

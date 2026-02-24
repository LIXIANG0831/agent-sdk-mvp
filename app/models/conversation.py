"""Conversation data models."""

from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel


class SSEEventType(str, Enum):
    """SSE event types for conversation streaming."""

    SESSION_INIT = "session_init"
    THINKING = "thinking"
    MESSAGE = "message"
    TOOL_USE = "tool_use"
    TOOL_RESULT = "tool_result"
    RESULT = "result"
    ERROR = "error"
    DONE = "done"


class ConversationRequest(BaseModel):
    """Request model for conversation endpoint."""

    message: str
    workspace_id: Optional[str] = None
    session_id: Optional[str] = None


class SSESessionInit(BaseModel):
    """SSE message payload for session initialization."""

    session_id: str


class SSEThinking(BaseModel):
    """SSE message payload for thinking content."""

    thinking: str


class SSEMessage(BaseModel):
    """SSE message payload for text content."""

    type: str = "text"
    content: str


class SSEToolUse(BaseModel):
    """SSE message payload for tool usage."""

    tool_name: str
    tool_input: dict[str, Any]
    tool_id: Optional[str] = None


class SSEToolResult(BaseModel):
    """SSE message payload for tool result."""

    tool_use_id: str
    content: str
    is_error: bool = False


class SSEResult(BaseModel):
    """SSE message payload for final result."""

    result: str
    usage: Optional[dict[str, Any]] = None


class SSEError(BaseModel):
    """SSE message payload for errors."""

    error: str
    code: str = "UNKNOWN_ERROR"
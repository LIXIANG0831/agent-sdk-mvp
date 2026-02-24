"""Conversation API routes."""

import json

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from app.models.conversation import ConversationRequest
from app.services.conversation_service import conversation_service
from app.utils import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/api/v1", tags=["conversation"])


@router.post("/conversation")
async def create_conversation(request: ConversationRequest):
    """Create a streaming conversation with Claude Agent.

    Returns SSE stream with events:
    - session_init: Session initialization with session_id
    - message: Text content from Claude
    - tool_use: Tool usage events
    - result: Final result with usage info
    - error: Error messages
    - done: Stream completed
    """
    logger.info(f"{'='*60}")
    logger.info(f"[Conversation] Starting conversation")
    logger.info(f"[Conversation] Message: {request.message}")
    logger.info(f"[Conversation] Workspace ID: {request.workspace_id}")
    logger.info(f"[Conversation] Session ID: {request.session_id or 'New session'}")
    logger.info(f"{'='*60}")
    logger.info(f"Starting conversation, workspace_id: {request.workspace_id}, session_id: {request.session_id}")

    async def stream_with_logging():
        """Stream SSE events with logging."""
        async for event in conversation_service.stream_conversation(
            message=request.message,
            workspace_id=request.workspace_id,
            session_id=request.session_id,
        ):
            # Parse and logger.info the event
            if event.startswith("event:"):
                lines = event.strip().split("\n")
                event_type = lines[0].replace("event: ", "")
                if len(lines) > 1 and lines[1].startswith("data:"):
                    data_str = lines[1].replace("data: ", "")
                    try:
                        data = json.loads(data_str)
                        logger.info(f"[LLM Response] Event: {event_type}")
                        if event_type == "session_init":
                            logger.info(f"  Session ID: {data.get('session_id', '')}")
                        elif event_type == "thinking":
                            thinking = data.get('thinking', '')
                            logger.info(f"  Thinking: {thinking[:100]}..." if len(thinking) > 100 else f"  Thinking: {thinking}")
                        elif event_type == "message":
                            content = data.get('content', '')
                            logger.info(f"  Content: {content[:100]}..." if len(content) > 100 else f"  Content: {content}")
                        elif event_type == "tool_use":
                            logger.info(f"  Tool: {data.get('tool_name', '')}")
                            logger.info(f"  Tool ID: {data.get('tool_id', '')}")
                            logger.info(f"  Input: {data.get('tool_input', {})}")
                        elif event_type == "tool_result":
                            logger.info(f"  Tool Use ID: {data.get('tool_use_id', '')}")
                            logger.info(f"  Is Error: {data.get('is_error', False)}")
                            content = data.get('content', '')
                            logger.info(f"  Content: {content[:100]}..." if len(content) > 100 else f"  Content: {content}")
                        elif event_type == "result":
                            logger.info(f"  Result: {data.get('result', '')}")
                            if data.get('usage'):
                                logger.info(f"  Usage: {data.get('usage')}")
                        elif event_type == "error":
                            logger.info(f"  Error: {data.get('error', '')}")
                        elif event_type == "done":
                            logger.info(f"[Conversation] Completed\n")
                    except json.JSONDecodeError:
                        logger.info(f"[LLM Response] Raw: {event}")
            yield event

    return StreamingResponse(
        stream_with_logging(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",  # Disable nginx buffering
        },
    )
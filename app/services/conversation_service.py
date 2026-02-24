"""Conversation service for streaming Claude Agent interactions."""

import json
from pathlib import Path
from typing import AsyncGenerator, Optional

from claude_agent_sdk import (
    ClaudeAgentOptions,
    ClaudeSDKClient,
    AssistantMessage,
    SystemMessage,
    UserMessage,
    TextBlock,
    ThinkingBlock,
    ToolUseBlock,
    ToolResultBlock,
    ResultMessage,
)

from app.config import settings
from app.models.conversation import (
    SSEError,
    SSEEventType,
    SSEMessage,
    SSEResult,
    SSESessionInit,
    SSEThinking,
    SSEToolResult,
    SSEToolUse,
)
from app.services.workspace_service import workspace_service
from app.utils import get_logger

logger = get_logger(__name__)


class ConversationService:
    """Service for handling conversation with Claude Agent."""

    def _create_sdk_client(
        self, cwd: Optional[Path] = None, session_id: Optional[str] = None
    ) -> ClaudeSDKClient:
        """Create and configure ClaudeSDKClient instance.

        Args:
            cwd: Working directory for the agent
            session_id: Session ID to resume an existing conversation
        """
        options = ClaudeAgentOptions(
            model=settings.model_name,
            permission_mode="bypassPermissions",
            allowed_tools=["Read", "Edit", "Write", "Glob", "Grep", "Bash"],
            env={
                "ANTHROPIC_AUTH_TOKEN": settings.anthropic_api_key,
                "ANTHROPIC_BASE_URL": settings.anthropic_base_url,
            },
            cwd=str(cwd) if cwd else None,
            resume=session_id if session_id else None,
        )
        return ClaudeSDKClient(options=options)

    def _format_sse_event(self, event_type: SSEEventType, data: dict) -> str:
        """Format data as SSE event string."""
        data_json = json.dumps(data, ensure_ascii=False)
        return f"event: {event_type.value}\ndata: {data_json}\n\n"

    async def stream_conversation(
        self,
        message: str,
        workspace_id: Optional[str] = None,
        session_id: Optional[str] = None,
    ) -> AsyncGenerator[str, None]:
        """Stream conversation with Claude Agent via SSE.

        Args:
            message: User message to send to Claude
            workspace_id: Optional workspace ID for file context
            session_id: Optional session ID to resume an existing conversation

        Yields:
            SSE formatted event strings
        """
        # Determine working directory
        cwd = None
        if workspace_id:
            if not workspace_service.workspace_exists(workspace_id):
                error = SSEError(error="Workspace not found", code="WORKSPACE_NOT_FOUND")
                yield self._format_sse_event(SSEEventType.ERROR, error.model_dump())
                return
            cwd = workspace_service.get_workspace_path(workspace_id)

        # Create SDK client and connect
        client = self._create_sdk_client(cwd=cwd, session_id=session_id)

        try:
            # Connect to Claude first
            await client.connect()

            # Send query to Claude
            await client.query(message)

            # Stream response messages
            async for msg in client.receive_response():
                msg_type = type(msg).__name__
                logger.debug(f"Received message type: {msg_type}")

                # Handle SystemMessage (session initialization)
                if isinstance(msg, SystemMessage):
                    if hasattr(msg, 'subtype') and msg.subtype == 'init':
                        if hasattr(msg, 'data') and isinstance(msg.data, dict):
                            session_id = msg.data.get('session_id')
                            if session_id:
                                sse_init = SSESessionInit(session_id=session_id)
                                yield self._format_sse_event(
                                    SSEEventType.SESSION_INIT, sse_init.model_dump()
                                )

                # Handle AssistantMessage
                elif isinstance(msg, AssistantMessage):
                    for block in msg.content:
                        # Handle ThinkingBlock
                        if isinstance(block, ThinkingBlock):
                            thinking = getattr(block, "thinking", "")
                            sse_thinking = SSEThinking(thinking=thinking)
                            yield self._format_sse_event(
                                SSEEventType.THINKING, sse_thinking.model_dump()
                            )

                        # Handle TextBlock
                        elif isinstance(block, TextBlock):
                            sse_msg = SSEMessage(content=block.text)
                            yield self._format_sse_event(
                                SSEEventType.MESSAGE, sse_msg.model_dump()
                            )

                        # Handle ToolUseBlock
                        elif isinstance(block, ToolUseBlock):
                            tool_name = getattr(block, "name", "unknown")
                            tool_input = getattr(block, "input", {})
                            tool_id = getattr(block, "id", None)
                            sse_tool = SSEToolUse(
                                tool_name=tool_name,
                                tool_input=tool_input,
                                tool_id=tool_id,
                            )
                            yield self._format_sse_event(
                                SSEEventType.TOOL_USE, sse_tool.model_dump()
                            )

                # Handle UserMessage (contains tool results)
                elif isinstance(msg, UserMessage):
                    for block in msg.content:
                        # Handle ToolResultBlock
                        if isinstance(block, ToolResultBlock):
                            tool_use_id = getattr(block, "tool_use_id", "")
                            content = getattr(block, "content", "")
                            is_error = getattr(block, "is_error", False)
                            sse_result = SSEToolResult(
                                tool_use_id=tool_use_id,
                                content=content,
                                is_error=is_error,
                            )
                            yield self._format_sse_event(
                                SSEEventType.TOOL_RESULT, sse_result.model_dump()
                            )

                # Handle ResultMessage (final result)
                elif isinstance(msg, ResultMessage):
                    result = SSEResult(
                        result=msg.result,
                        usage=msg.usage if hasattr(msg, "usage") else None,
                    )
                    yield self._format_sse_event(SSEEventType.RESULT, result.model_dump())

            # Send done event
            yield self._format_sse_event(SSEEventType.DONE, {})

        except Exception as e:
            logger.exception(f"Error in conversation: {e}")
            error = SSEError(error=str(e), code="CONVERSATION_ERROR")
            yield self._format_sse_event(SSEEventType.ERROR, error.model_dump())

        finally:
            # Ensure client is disconnected
            try:
                await client.disconnect()
            except Exception as e:
                logger.warning(f"Error disconnecting client: {e}")


# Global conversation service instance
conversation_service = ConversationService()
"""Test script to verify claude-agent-sdk behavior."""

import asyncio
import logging
import os
import sys

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from claude_agent_sdk import ClaudeAgentOptions, ClaudeSDKClient, ResultMessage

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


async def test_sdk_client():
    """Test ClaudeSDKClient directly."""
    logger.info("=" * 60)
    logger.info("Testing ClaudeSDKClient directly")
    logger.info("=" * 60)

    # Check environment
    api_key = os.environ.get("ANTHROPIC_API_KEY", "")
    base_url = os.environ.get("ANTHROPIC_BASE_URL", "https://api.anthropic.com")
    logger.info(f"ANTHROPIC_API_KEY set: {bool(api_key)}")
    logger.info(f"ANTHROPIC_BASE_URL: {base_url}")

    options = ClaudeAgentOptions(
        model="claude-sonnet-4-5-20250929",
        permission_mode="bypassPermissions",
        env={
            "ANTHROPIC_API_KEY": api_key,
            "ANTHROPIC_BASE_URL": base_url,
        },
    )

    logger.info(f"Options created: model={options.model}, permission_mode={options.permission_mode}")

    client = ClaudeSDKClient(options=options)

    prompt = "Say 'Hello World' and nothing else."

    logger.info("Calling client.connect()...")
    try:
        await client.connect(prompt=prompt)
        logger.info("client.connect() returned successfully")
    except Exception as e:
        logger.exception(f"client.connect() failed: {e}")
        return

    logger.info("Starting to receive messages...")
    message_count = 0
    try:
        async for message in client.receive_messages():
            message_count += 1
            msg_type = type(message).__name__
            logger.info(f"[Message #{message_count}] Type: {msg_type}")
            logger.info(f"[Message #{message_count}] Full message: {message}")

            if isinstance(message, ResultMessage):
                logger.info(f"[Message #{message_count}] Result: {message.result}")
                if message.usage:
                    logger.info(f"[Message #{message_count}] Usage: {message.usage}")
                break
    except Exception as e:
        logger.exception(f"Error receiving messages: {e}")
    finally:
        logger.info("Calling client.disconnect()...")
        await client.disconnect()
        logger.info("client.disconnect() completed")

    logger.info(f"Total messages received: {message_count}")


async def test_sdk_query():
    """Test using the query function instead."""
    from claude_agent_sdk import query

    logger.info("=" * 60)
    logger.info("Testing query() function")
    logger.info("=" * 60)

    api_key = os.environ.get("ANTHROPIC_API_KEY", "")
    base_url = os.environ.get("ANTHROPIC_BASE_URL", "https://api.anthropic.com")

    options = ClaudeAgentOptions(
        model="claude-sonnet-4-5-20250929",
        permission_mode="bypassPermissions",
        env={
            "ANTHROPIC_API_KEY": api_key,
            "ANTHROPIC_BASE_URL": base_url,
        },
    )

    prompt = "Say 'Hello World' and nothing else."

    logger.info("Calling query()...")
    message_count = 0
    try:
        async for message in query(prompt=prompt, options=options):
            message_count += 1
            msg_type = type(message).__name__
            logger.info(f"[Message #{message_count}] Type: {msg_type}")

            if isinstance(message, ResultMessage):
                logger.info(f"[Message #{message_count}] Result: {message.result}")
                if message.usage:
                    logger.info(f"[Message #{message_count}] Usage: {message.usage}")
                break
    except Exception as e:
        logger.exception(f"Error in query: {e}")

    logger.info(f"Total messages received: {message_count}")


if __name__ == "__main__":
    logger.info("Starting SDK test...")
    logger.info(f"Python: {sys.version}")

    # Test 1: Direct client
    asyncio.run(test_sdk_client())

    logger.info("\n" + "=" * 60 + "\n")

    # Test 2: Query function
    asyncio.run(test_sdk_query())

    logger.info("SDK test completed.")
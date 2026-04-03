"""
Claude QA Agent — reasoning loop.

Uses the Anthropic API with tool_use to autonomously:
  1. Inspect the mobile screen (get_screen_state, take_screenshot)
  2. Read device logs (get_device_logs)
  3. Interact with the app (run_appium_action)
  4. Diagnose failures and propose fixes

Each step is streamed back to the caller as AgentEvent objects
so the React dashboard can display live reasoning.
"""

import asyncio
import os
from typing import AsyncGenerator, Optional

import anthropic

from appium_tools import TOOL_SCHEMAS, TOOLS
from session_store import AgentEvent, store

MODEL = os.getenv("CLAUDE_MODEL", "claude-sonnet-4-5")
MAX_TOKENS = 4096
MAX_ITERATIONS = 10   # guard against infinite loops

SYSTEM_PROMPT = """You are a mobile QA agent. Your job is to analyze Appium test failures
and determine the root cause.

When given a failing test and its error, you will:
1. Use get_screen_state to understand what is currently on screen
2. Use take_screenshot to visually inspect the UI
3. Use get_device_logs to check for crashes or backend errors
4. Use run_appium_action if you need to navigate to reproduce the issue
5. Synthesize your findings into a clear diagnosis:
   - Root cause (selector issue / timing / real bug / environment)
   - Confidence level (high / medium / low)
   - Suggested fix
   - Whether the fix requires a test change or an app fix

Be concise. Think step by step. Stop when you have enough information to give a confident answer.
"""


async def run_agent(
    session_id: str,
    test_name: str,
    error_message: str,
    stack_trace: Optional[str] = None,
) -> AsyncGenerator[AgentEvent, None]:
    """
    Run the agent reasoning loop for a failed test.
    Yields AgentEvent objects as Claude reasons through the failure.
    """
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

    user_message = f"""A mobile test has failed. Please analyze the failure.

Test: {test_name}
Error: {error_message}
{"Stack trace: " + stack_trace if stack_trace else ""}

Start by checking the current screen state, then investigate the logs.
Provide your diagnosis when you have enough information."""

    messages = [{"role": "user", "content": user_message}]

    store.update_status(session_id, "running")

    event = AgentEvent(type="thought", content=f"Starting analysis of: {test_name}")
    store.add_event(session_id, event)
    yield event

    iteration = 0

    while iteration < MAX_ITERATIONS:
        iteration += 1

        # Call Claude with tools
        try:
            response = client.messages.create(
                model=MODEL,
                max_tokens=MAX_TOKENS,
                system=SYSTEM_PROMPT,
                tools=TOOL_SCHEMAS,
                messages=messages,
            )
        except anthropic.APIError as e:
            error_event = AgentEvent(type="error", content=f"API error: {e}")
            store.add_event(session_id, error_event)
            yield error_event
            store.update_status(session_id, "failed", str(e))
            return

        # Process response content blocks
        tool_calls = []
        text_content = []

        for block in response.content:
            if block.type == "text":
                text_content.append(block.text)
            elif block.type == "tool_use":
                tool_calls.append(block)

        # Emit any text reasoning
        if text_content:
            thought = "\n".join(text_content)
            event = AgentEvent(type="thought", content=thought)
            store.add_event(session_id, event)
            yield event

        # If no tool calls and stop_reason is end_turn — we're done
        if response.stop_reason == "end_turn" and not tool_calls:
            final = "\n".join(text_content) if text_content else "Analysis complete."
            store.update_status(session_id, "completed", final)
            answer_event = AgentEvent(type="answer", content=final)
            store.add_event(session_id, answer_event)
            yield answer_event
            return

        # Execute tool calls
        tool_results = []
        for tool_call in tool_calls:
            tool_name = tool_call.name
            tool_args = tool_call.input

            call_event = AgentEvent(
                type="tool_call",
                tool=tool_name,
                content=f"Calling {tool_name}({tool_args})",
            )
            store.add_event(session_id, call_event)
            yield call_event

            # Execute the tool
            tool_fn = TOOLS.get(tool_name)
            if tool_fn:
                try:
                    result = tool_fn(tool_args)
                except Exception as e:
                    result = {"error": str(e)}
            else:
                result = {"error": f"Unknown tool: {tool_name}"}

            result_event = AgentEvent(
                type="tool_result",
                tool=tool_name,
                content=str(result)[:500],  # truncate for display
            )
            store.add_event(session_id, result_event)
            yield result_event

            tool_results.append({
                "type":        "tool_result",
                "tool_use_id": tool_call.id,
                "content":     str(result),
            })

        # Add assistant turn + tool results to message history
        messages.append({"role": "assistant", "content": response.content})
        messages.append({"role": "user",      "content": tool_results})

    # Max iterations reached
    timeout_event = AgentEvent(
        type="error",
        content=f"Max iterations ({MAX_ITERATIONS}) reached without conclusion.",
    )
    store.add_event(session_id, timeout_event)
    yield timeout_event
    store.update_status(session_id, "failed", "Max iterations reached")

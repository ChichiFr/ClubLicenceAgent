from __future__ import annotations

import asyncio
import sys
from typing import Any

from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from clublicence_agent.agents.orchestrator import root_agent


APP_NAME = "club_licence_agent"
USER_ID = "demo_admin"
SESSION_ID = "demo_session"


def load_local_env_file(path: str = ".env") -> None:
    """Load simple KEY=VALUE lines from a local .env file if present."""

    from os import environ
    from pathlib import Path

    env_path = Path(path)
    if not env_path.exists():
        return

    for line in env_path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


async def run_root_agent_prompt(prompt: str) -> list[dict[str, Any]]:
    """Run the ADK root agent against one prompt and return simplified events."""

    if root_agent is None:
        return [
            {
                "type": "error",
                "author": "system",
                "text": "Root agent is not available. Check that google-adk is installed.",
            }
        ]

    session_service = InMemorySessionService()
    await session_service.create_session(
        app_name=APP_NAME,
        user_id=USER_ID,
        session_id=SESSION_ID,
    )

    runner = Runner(
        app_name=APP_NAME,
        agent=root_agent,
        session_service=session_service,
    )

    message = types.Content(
        role="user",
        parts=[types.Part(text=prompt)],
    )

    events: list[dict[str, Any]] = []
    try:
        async for event in runner.run_async(
            user_id=USER_ID,
            session_id=SESSION_ID,
            new_message=message,
        ):
            events.extend(simplify_adk_event(event))
    except Exception as exc:
        events.append(
            {
                "type": "error",
                "author": "system",
                "text": (
                    f"Root agent run failed: {type(exc).__name__}. "
                    "This often happens when the Gemini free-tier quota is exhausted. "
                    "The local deterministic and Streamlit multi-agent demo paths can still be used."
                ),
            }
        )

    return events


def simplify_adk_event(event: Any) -> list[dict[str, Any]]:
    """Extract only useful display events from one raw ADK event."""

    if not event.content or not event.content.parts:
        return []

    simplified_events: list[dict[str, Any]] = []
    for part in event.content.parts:
        function_call = getattr(part, "function_call", None)
        if function_call:
            simplified_events.append(
                {
                    "type": "tool_call",
                    "author": event.author,
                    "name": function_call.name,
                    "args": dict(function_call.args or {}),
                }
            )
            continue

        function_response = getattr(part, "function_response", None)
        if function_response:
            simplified_events.append(
                {
                    "type": "tool_response",
                    "author": event.author,
                    "name": function_response.name,
                }
            )
            continue

        text = getattr(part, "text", None)
        if text:
            simplified_events.append(
                {
                    "type": "text",
                    "author": event.author,
                    "text": text,
                }
            )

    return simplified_events


def run_demo_prompt() -> list[dict[str, Any]]:
    """Run a demo prompt that should cause the LLM to call the multi-agent tool."""

    load_local_env_file()
    prompt = (
        "Run the multi-agent workflow for synthetic player P-001 with friendly tone. "
        "Summarize the license status, missing items, draft email status, and agent steps."
    )
    return asyncio.run(run_root_agent_prompt(prompt))


def print_demo_events(events: list[dict[str, Any]]) -> None:
    """Print ADK events in a human-readable demo format."""

    print("ClubLicence Agent ADK demo")
    print()

    for event in events:
        event_type = event["type"]
        if event_type == "tool_call":
            args = ", ".join(f"{key}={value!r}" for key, value in event["args"].items())
            print(f"Tool called: {event['name']}({args})")
        elif event_type == "tool_response":
            print(f"Tool completed: {event['name']}")
        elif event_type == "text":
            print()
            print("Final answer:")
            print()
            print(event["text"])
        elif event_type == "error":
            print(f"Error: {event['text']}")


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except AttributeError:
        pass

    print_demo_events(run_demo_prompt())

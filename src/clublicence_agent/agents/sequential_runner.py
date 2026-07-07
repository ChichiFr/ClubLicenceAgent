from __future__ import annotations

import asyncio
import sys
from typing import Any

from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from clublicence_agent.agents.adk_runner import (
    load_local_env_file,
    print_demo_events,
    simplify_adk_event,
)
from clublicence_agent.agents.sequential_agent import sequential_agent


APP_NAME = "club_licence_sequential_agent"
USER_ID = "demo_admin"
SESSION_ID = "sequential_demo_session"


async def run_sequential_agent_prompt(prompt: str) -> list[dict[str, Any]]:
    """Run the ADK SequentialAgent demo against one prompt."""

    if sequential_agent is None:
        return [
            {
                "type": "error",
                "author": "system",
                "text": "SequentialAgent is not available. Check specialist agent setup.",
            }
        ]

    session_service = InMemorySessionService()
    await session_service.create_session(
        app_name=APP_NAME,
        user_id=USER_ID,
        session_id=SESSION_ID,
        state={
            "player_id": "P-001",
            "tone": "friendly",
        },
    )

    runner = Runner(
        app_name=APP_NAME,
        agent=sequential_agent,
        session_service=session_service,
    )

    message = types.Content(
        role="user",
        parts=[
            types.Part(
                text=(
                    f"{prompt}\n\n"
                    "The session state contains player_id='P-001' and tone='friendly'. "
                    "Each specialist agent should use its available tool with that same "
                    "synthetic player_id. Keep outputs draft-only when communication is involved."
                )
            )
        ],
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
                    f"SequentialAgent run failed: {type(exc).__name__}. "
                    "This often happens when the Gemini free-tier quota is exhausted; "
                    "retry after the quota reset or keep the stable run_multi_agent_workflow path for the demo."
                ),
            }
        )

    return events


def run_sequential_demo_prompt() -> list[dict[str, Any]]:
    """Run the sequential workflow demo for Lucas Martin."""

    load_local_env_file()
    prompt = (
        "Run the ClubLicence sequential workflow for synthetic player P-001 "
        "with friendly tone. Summarize each specialist agent result."
    )
    return asyncio.run(run_sequential_agent_prompt(prompt))


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except AttributeError:
        pass

    print_demo_events(run_sequential_demo_prompt())

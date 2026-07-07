from __future__ import annotations

from typing import Any

from google.adk.agents import SequentialAgent

from clublicence_agent.agents.checklist_agent import checklist_agent
from clublicence_agent.agents.communication_agent import communication_agent
from clublicence_agent.agents.dashboard_agent import dashboard_agent
from clublicence_agent.agents.intake_agent import intake_agent
from clublicence_agent.agents.status_agent import status_agent
from clublicence_agent.agents.verification_agent import verification_agent


SEQUENTIAL_AGENT_DESCRIPTION = """
ADK SequentialAgent topology for the ClubLicence Agent workflow.

This runs the specialist agents in the intended administrative order:
Intake, Checklist, Verification, Status, Communication, Dashboard.
"""


def build_sequential_agent() -> Any:
    """Create the ADK SequentialAgent topology for the specialist agents."""

    sub_agents = [
        intake_agent,
        checklist_agent,
        verification_agent,
        status_agent,
        communication_agent,
        dashboard_agent,
    ]

    missing_agents = [
        agent_name
        for agent_name, agent in zip(
            [
                "IntakeAgent",
                "ChecklistAgent",
                "VerificationAgent",
                "StatusAgent",
                "CommunicationAgent",
                "DashboardAgent",
            ],
            sub_agents,
        )
        if agent is None
    ]
    if missing_agents:
        raise RuntimeError(f"Cannot build SequentialAgent; missing agents: {missing_agents}")

    return SequentialAgent(
        name="ClubLicenceSequentialWorkflow",
        description=SEQUENTIAL_AGENT_DESCRIPTION,
        sub_agents=sub_agents,
    )


try:
    sequential_agent = build_sequential_agent()
except RuntimeError:
    sequential_agent = None

# ClubLicence Agent

AI administrative assistant for French amateur basketball clubs.

The MVP helps a volunteer check a synthetic player registration file, identify
missing documents, assign a license status, and automatically generate a French
follow-up email draft.

This project uses fake data only. It does not submit official FFBB licenses,
process payments, interpret medical documents, or send real emails.

## Demo video

[Watch the demo video](https://youtu.be/R3JHwk0GqAM)

## Screenshots

![ClubLicence Agent dashboard](assets/dashboard-overview.jpeg)

![Player file and file overview](assets/player-file-overview.jpeg)

## Current milestone

The current runnable slice includes a deterministic workflow, a Streamlit
dashboard, and an ADK multi-agent demo path:

```text
synthetic player file
-> checklist verification
-> missing item detection
-> license status
-> automatic French email draft
-> dashboard display
```

The deterministic path remains the reliable demo fallback. The ADK path shows
the agent orchestration around the same tested business rules.

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Run the dashboard

```powershell
streamlit run src/clublicence_agent/app.py
```

## Run tests

```powershell
python -m unittest discover -s tests
```

## Project structure

```text
data/
  checklist.json      Synthetic demo checklist
  players.json        Synthetic demo players
src/clublicence_agent/
  app.py              Streamlit dashboard
  workflow.py         End-to-end workflow function
  agents/             ADK orchestration and specialist agents
  tools/              Deterministic business-rule tools
tests/
  test_license_workflow.py
```

## Safety rules

- Synthetic players only.
- Draft emails only.
- No real parent/player emails.
- No medical interpretation.
- The checklist is a demo checklist, not official FFBB rules.

# PC Performance Dashboard

## About the project

We are making a dashboard that will show basic performance information from a computer in one place. Our current plan is to display CPU usage, memory usage, and disk usage.

This is a student project for our Software Construction and Development course. We are still deciding which operating system and programming tools to use, so some details may change as we work on it.

## Group members

- **Bushra Asad** — Frontend and dashboard
- **Maaz Arshad Akhund** — Backend and system data


We will both help connect the two parts, review the project, and contribute using our own GitHub accounts.

## Contributions and roles

### Maaz Arshad Akhund

- Look into how to collect performance information from the computer.
- Work on the backend code that collects and prepares the readings.
- Handle cases where a reading is unavailable.

### Bushra Asad

- Plan and build the dashboard screen.
- Display the readings with clear labels.
- Connect the screen to the collected data.

### Both

- Decide which features are included in the first version.
- Connect and review the frontend and backend.
- Update the project notes and requirements as the work changes.

## Current status

The **backend** is implemented in `backend/` using Python and FastAPI (async REST + WebSocket API, defensive `psutil` collectors, threshold warnings, history buffer, and a read-only async web scraper with caching and offline fallback). The **frontend** will be attached next using [backend/API_CONTRACT.md](backend/API_CONTRACT.md).

## Planned first features

- Show CPU usage.
- Show memory usage.
- Show disk usage.
- Refresh the readings while the dashboard is open.
- Show a message if a reading is unavailable.

These are our current plans and may change as we develop the project.

## Project versions

Our first planned version is **v0.1.0**. We will use Git tags to mark project versions after the related work has been committed. We will add later version details as the project develops.

## Repository contents

- `README.md` — project overview and current status
- `Doc/` — project requirements document
- `milestone_documentation/` — milestone documentation and UML diagrams
- `backend/` — Python FastAPI backend (API contract, source code, dependencies, and tests)

## Running the project

See [backend/README.md](backend/README.md) for full setup instructions. Quick start on Windows PowerShell:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
uvicorn pc_dashboard.main:app --app-dir src --reload --host 127.0.0.1 --port 8000
```

Interactive API docs will be available at http://127.0.0.1:8000/docs.

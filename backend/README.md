# Backend guide

The backend is a Python package that reads local system metrics and can provide them to other programs through a FastAPI web service. The main project guide is [the repository README](../README.md); this file explains the backend in more detail.

## What it does

- Reads CPU, memory, disk, operating system, uptime, and battery information.
- Checks readings against warning and critical thresholds.
- Keeps a limited in-memory history for charts.
- Provides REST endpoints and a WebSocket stream.
- Can fetch short public reference notes for its advisories endpoint. If the internet is unavailable, it returns built-in notes.

The service listens on `127.0.0.1` by default, so it is only available from the same computer. It does not save performance readings to a database. The separate desktop app calls the collector functions directly and does not need this API service to run.

## How the code is organized

```text
backend/
├── .env.example
├── API_CONTRACT.md
├── pyproject.toml
├── requirements.txt
├── requirements-dev.txt
├── src/pc_dashboard/
│   ├── main.py                 creates and runs the FastAPI application
│   ├── config.py               reads and validates PCD_* settings
│   ├── logging_config.py       configures application logs
│   ├── api/
│   │   ├── dependencies.py     gives routes access to shared services
│   │   └── routes/             health, metrics, settings, advisories, WebSocket
│   ├── collectors/             CPU, memory, disk, system, hardware, and warnings
│   ├── models/schemas.py       validates API requests and responses
│   ├── services/
│   │   ├── telemetry.py        samples metrics, tracks history, and serves subscribers
│   │   └── scraper.py          fetches and caches public reference notes
│   └── utils/formatting.py     shared units, timestamps, and formatting helpers
└── tests/                      collector, service, and API tests
```

### What happens when the API starts

1. `main.py` loads the settings and creates shared telemetry and advisory services.
2. The telemetry service takes an initial sample and then collects new readings at the configured interval.
3. Blocking system calls are run in worker threads so they do not hold up the async API.
4. REST requests return the latest sample. WebSocket clients receive new samples as they are collected.
5. On shutdown, background tasks and the HTTP client are closed.

Readings that the operating system cannot provide have an `unavailable` status and an explanation. Clients should check the status before using a number.

## Install and start the API on Windows

From the repository root, create the shared project environment and install backend development requirements:

```powershell
py -3.12 -m venv backend\.venv
.\backend\.venv\Scripts\python.exe -m pip install --upgrade pip
.\backend\.venv\Scripts\python.exe -m pip install -r backend\requirements-dev.txt
```

Then start the API from this `backend` folder:

```powershell
Set-Location backend
.\.venv\Scripts\python.exe -m uvicorn pc_dashboard.main:app --app-dir src --reload --host 127.0.0.1 --port 8000
```

The working directory matters: it is where the optional `.env` file is read from. To change the defaults, copy `.env.example` to `.env` in this `backend` folder and edit values such as:

| Setting | Meaning |
| --- | --- |
| `PCD_HOST`, `PCD_PORT` | Address and port for the API |
| `PCD_REFRESH_INTERVAL_SECONDS` | How often metrics are collected |
| `PCD_HISTORY_MAX_ITEMS` | Maximum number of history points kept in memory |
| `PCD_*_WARNING_PERCENT`, `PCD_*_CRITICAL_PERCENT` | CPU, memory, and disk alert levels |
| `PCD_SCRAPER_ENABLED` | Turn public reference-note fetching on or off |

Open <http://127.0.0.1:8000/docs> for the interactive API guide or <http://127.0.0.1:8000/redoc> for the alternate guide.

## API at a glance

All versioned HTTP endpoints start with `/api/v1`.

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/api/v1/health` | Service and collector status |
| `GET` | `/api/v1/metrics` | Latest CPU, memory, disk, system, and warning data |
| `GET` | `/api/v1/metrics/cpu` | CPU usage and core information |
| `GET` | `/api/v1/metrics/memory` | Memory and swap information |
| `GET` | `/api/v1/metrics/disk` | Disk usage and partitions |
| `GET` | `/api/v1/metrics/system` | Operating system, uptime, and battery |
| `GET` | `/api/v1/metrics/warnings` | Active warning and critical alerts |
| `GET` | `/api/v1/metrics/history` | Recent readings, oldest first |
| `GET`, `PATCH` | `/api/v1/settings` | Read or change thresholds and refresh interval |
| `GET` | `/api/v1/advisories` | Public reference notes, with offline fallback |
| `WS` | `/ws/metrics` | Live metric snapshots |

See [API_CONTRACT.md](API_CONTRACT.md) for field definitions, examples, unavailable-value handling, and error responses.

## Privacy

CPU, memory, disk, and hardware readings are collected on the local computer. They are not sent to an external server. The optional advisory scraper sends read-only web requests to public reference pages; it does not include local readings in those requests. Disable it with `PCD_SCRAPER_ENABLED=false` if you do not want the API to access those pages.

## Tests and lint

Run these commands from this `backend` folder:

```powershell
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe -m ruff check src tests
```

For the combined desktop and backend setup, installation, and user instructions, see [the repository README](../README.md).

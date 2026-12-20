# PC Performance Dashboard — Backend

Modular, asynchronous **FastAPI** backend for the Software Construction & Development (SCD) semester project **PC Performance Dashboard**.

- **Author:** Maaz Arshad Akhund (Backend & system data)
- **Partner:** Bushra Asad (Frontend & dashboard — connects via REST / WebSocket API)

## How this backend satisfies course requirements

| Requirement | Where it lives |
| --- | --- |
| Functions / modular programming | Separate packages for `collectors/`, `services/`, `api/routes/`, `models/`, and `utils/`. |
| Web scraping | `services/scraper.py` uses `httpx.AsyncClient` + `BeautifulSoup` to fetch read-only public reference notes (CPU, RAM, disk) with TTL caching and offline fallback. |
| Async where it makes sense | FastAPI async handlers, background `asyncio` sampler loop, concurrent `asyncio.gather()` + `asyncio.to_thread()` around blocking `psutil` calls, async HTTP client, and WebSocket streaming. |
| Meaningful names, clean code | PEP 8, full type annotations, docstrings, Pydantic v2 schemas, centralized `Settings`, Ruff linting config. |
| Defensive programming | Safe wrappers around every hardware/OS reading (`status: "available" \| "unavailable"` + `message`), division-by-zero guards, bounded history buffer, input validation, timeouts, offline fallback, and global JSON error handlers. |
| Use of API | Versioned REST API (`/api/v1/*`) + WebSocket (`/ws/metrics`) + interactive OpenAPI docs (`/docs` & `/redoc`). |
| Dependency & package managers | Standard `pyproject.toml`, `requirements.txt`, `requirements-dev.txt`, and `.venv` virtual environment. |

> **Privacy (NFR-05):** All PC performance metrics stay local on your machine. The web scraper only sends read-only `GET` requests to public reference pages and never transmits local system data.

## Quick start (Windows PowerShell)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
pip install --no-build-isolation --no-deps -e .
```

Copy `.env.example` to `.env` if you want to customize ports, refresh interval, thresholds, CORS origins, or scraping settings:

```powershell
Copy-Item .env.example .env
```

Start the server:

```powershell
uvicorn pc_dashboard.main:app --app-dir src --reload --host 127.0.0.1 --port 8000
```

Or if installed in editable mode:

```powershell
python -m pc_dashboard.main
```

Once running, open:
- Swagger UI (interactive docs): http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc
- Health check: http://127.0.0.1:8000/api/v1/health
- Combined metrics: http://127.0.0.1:8000/api/v1/metrics

## Running tests & lint

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe -m ruff check src tests
```

## Project structure

```text
backend/
├── .env.example
├── API_CONTRACT.md         # Exact JSON contract for attaching the frontend
├── pyproject.toml
├── requirements.txt
├── requirements-dev.txt
├── src/pc_dashboard/
│   ├── main.py             # FastAPI app factory, lifespan, CORS, error handlers
│   ├── config.py           # Typed settings loaded from env / .env
│   ├── logging_config.py
│   ├── utils/formatting.py # Unit conversion, safe percent, duration formatting
│   ├── models/schemas.py   # Pydantic v2 response/request contracts
│   ├── collectors/         # Defensive CPU, memory, disk, system & alert modules
│   ├── services/           # Async TelemetryService & AdvisoryScraperService
│   └── api/routes/         # Health, metrics, settings, advisories, WebSocket
└── tests/                  # Pytest unit, scraper, and API integration tests
```

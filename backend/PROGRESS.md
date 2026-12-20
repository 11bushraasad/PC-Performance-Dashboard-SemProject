# PC Performance Dashboard — Backend Progress Notes

Saved: `2026-12-19`

## Current State

- The **backend only** is complete inside `backend/` (Python 3.14.10 + FastAPI + `psutil` + `httpx` + `BeautifulSoup`).
- The **frontend** (being built by Bushra Asad) has **not** been attached yet.
- Repo changes are currently unstaged (`M README.md`, `?? .gitignore`, `?? backend/`) — nothing committed or pushed yet.

## Course Requirements Covered

- **Functions / modular programming:** `config.py`, `logging_config.py`, `utils/formatting.py`, `models/schemas.py`, `collectors/{cpu,memory,disk,system,alerts}.py`, `services/{telemetry,scraper}.py`, `api/routes/{health,metrics,settings,advisories,ws}.py`.
- **Web scraping:** `services/scraper.py` scrapes read-only public Wikipedia summaries (`cpu`, `memory`, `disk`) asynchronously using `httpx.AsyncClient` + `BeautifulSoup`, with TTL caching and offline fallback (no local PC metrics ever sent externally, preserving NFR-05).
- **Async:** FastAPI async routes, `asyncio.gather()` + `asyncio.to_thread()` for non-blocking `psutil` reads, background sampling loop, bounded `deque` history, and WebSocket streaming (`WS /ws/metrics`).
- **Clean code & meaningful names:** PEP 8, type annotations, docstrings, Pydantic v2 models, Ruff (`All checks passed!`).
- **Defensive programming:** Safe `status: "available" | "unavailable"` + `message` on every reading (FR-06 / NFR-04), safe math helpers, input validation, timeouts, offline fallback, and structured JSON error handlers.
- **API:** Versioned REST API (`/api/v1/*`), WebSocket (`/ws/metrics`), Swagger UI (`/docs`), ReDoc (`/redoc`).
- **Dependency & package management:** `pyproject.toml`, `requirements.txt`, `requirements-dev.txt`, and `backend/.venv`.

## Verification Completed

- `ruff check src tests` → `All checks passed!`
- `pytest -q` → `19 passed` in `8.57s`
- Live smoke test → real Windows CPU, RAM, Disk, System uptime, Battery, and `Health` all available; live 3/3 Wikipedia scrape (`SOURCE: live_scrape NOTE: None`).

## Commands to Resume

Start the backend:

```powershell
cd backend
.\.venv\Scripts\python.exe -m uvicorn pc_dashboard.main:app --app-dir src --reload --host 127.0.0.1 --port 8000
```

- Swagger UI: `http://127.0.0.1:8000/docs`
- Live JSON metrics: `http://127.0.0.1:8000/api/v1/metrics`
- API contract for frontend: `backend/API_CONTRACT.md`

## Next Step

When ready, share Bushra's frontend (web UI or desktop app) to attach it to `/api/v1/*` and `WS /ws/metrics`, then optionally commit/tag the version (`v0.2.0`) in Git.

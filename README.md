# PC Performance Dashboard

A Windows desktop app for checking a computer's performance and hardware details. It also includes an optional API for other apps that need to read system metrics.

## Download and run the app

**You do not need Python, Git, or Node.js to run the published Windows app.**

1. Open the project's [GitHub Releases](https://github.com/11bushraasad/PC-Performance-Dashboard-SemProject/releases).
2. Open the latest release and find **Assets**.
3. Download **`MONITOR.exe`**. Do not download the “Source code” archive if you only want to run the app.
4. Open the downloaded `MONITOR.exe`.

The executable is for 64-bit Windows. If you do not see `MONITOR.exe` in a release's Assets, the project owner has not uploaded the executable to that release yet. A normal GitHub repository upload contains the source code, not this generated app file.

## What the app does

- **Overview:** shows current CPU, RAM, and disk usage.
- **Performance:** shows recent readings, charts, CPU core activity, memory/swap use, and disk partitions.
- **System Details:** shows information about the computer, processor, memory, storage, motherboard, graphics, display, and battery when the computer provides it.
- **Settings:** lets you adjust refresh behavior, warning thresholds, theme, and text size.
- **Desktop alerts:** displays a Windows pop-up when CPU, RAM, or disk reaches its warning threshold. It alerts once, then waits for usage to drop below the threshold before alerting again.

Some hardware details are Windows-specific. If a reading is not available, the app labels it unavailable instead of treating it as zero.

## How the project works

The repository has two main parts:

1. **Desktop app** (`frontend/desktop/`) — the PySide6 interface that people use. The root `desktop_app.py` starts it and connects it to the local computer's system readings.
2. **Backend** (`backend/`) — Python functions that collect and check system readings, plus an optional FastAPI service for other programs.

The desktop app calls the backend collector functions directly. It does **not** need the API server to be running. Other apps can run the optional API and read metrics over REST or WebSocket.

```text
desktop_app.py
  -> frontend/desktop/monitor/   screens, widgets, themes, and saved preferences
  -> backend/src/pc_dashboard/  system collectors and shared logic

Optional API server
  -> backend/src/pc_dashboard/api/       REST and WebSocket routes
  -> backend/src/pc_dashboard/services/  async sampling, history, and public advisories
```

### Project techniques

- **Modular programming:** screens, collectors, API routes, and services are separated into focused files and functions.
- **Asynchronous work:** the API samples system readings in the background and can stream updates to connected clients.
- **Web scraping:** the optional advisories feature fetches public reference information. It does not send local computer readings to those websites.
- **API:** FastAPI provides REST endpoints and a WebSocket feed for other programs.
- **Defensive programming:** invalid or missing system values are handled as unavailable; API input and settings are validated.
- **Dependencies:** Python packages are listed in `backend/requirements.txt`, `backend/requirements-dev.txt`, and `frontend/desktop/requirements.txt` and installed with pip.

## Publish the executable on GitHub

If you maintain this repository and want users to download the app:

1. Build the Windows executable from the repository root:

   ```powershell
   .\build_exe.ps1
   ```

2. This creates **`dist\MONITOR.exe`**.
3. On GitHub, open the repository's **Releases** page and choose **Create a new release**.
4. Choose a version tag, such as `v1.0.0`.
5. Attach **`dist\MONITOR.exe`** to the release and publish it.
6. Users can then follow the download steps at the top of this README.

The `dist/` folder is intentionally excluded from normal Git uploads. This keeps the large generated executable out of the source-code history; attach it to a GitHub Release instead.

## Run from source (developers)

To run or modify the Python source, install 64-bit Python 3.11 or newer. From the repository root, run:

```powershell
py -3.12 -m venv backend\.venv
.\backend\.venv\Scripts\python.exe -m pip install --upgrade pip
.\backend\.venv\Scripts\python.exe -m pip install -r backend\requirements-dev.txt -r frontend\desktop\requirements.txt
.\backend\.venv\Scripts\python.exe desktop_app.py
```

To run a sample-data preview instead of live system readings:

```powershell
.\backend\.venv\Scripts\python.exe frontend\desktop\preview.py
```

## Run the optional API

The API is for developers or other programs that want to request metrics. It is not required for the desktop app. From the repository root:

```powershell
Set-Location backend
.\.venv\Scripts\python.exe -m uvicorn pc_dashboard.main:app --app-dir src --reload --host 127.0.0.1 --port 8000
```

While it is running, open:

- API guide: <http://127.0.0.1:8000/docs>
- Health check: <http://127.0.0.1:8000/api/v1/health>
- Latest metrics: <http://127.0.0.1:8000/api/v1/metrics>

See [the API contract](backend/API_CONTRACT.md) for all endpoints and response formats. Optional settings are documented in `backend/.env.example`.

## Tests

Run backend tests and lint:

```powershell
Set-Location backend
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m ruff check src tests
Set-Location ..
```

Run desktop tests from the repository root:

```powershell
$env:PYTHONPATH = (Resolve-Path .\frontend\desktop).Path
.\backend\.venv\Scripts\python.exe -m unittest discover -s .\frontend\desktop\tests -v
```

## Main folders

| Path | Contents |
| --- | --- |
| `desktop_app.py` | Starts the live desktop app |
| `build_exe.ps1` | Builds `dist\MONITOR.exe` |
| `frontend/desktop/` | Desktop interface, fonts, screenshots, and tests |
| `backend/src/pc_dashboard/` | System collectors, API, and supporting services |
| `backend/tests/` | Backend tests |
| `frontend/web-prototype/` | Older React/Vite prototype; not connected to live system data |

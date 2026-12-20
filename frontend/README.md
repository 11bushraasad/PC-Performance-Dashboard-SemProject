# MONITOR · System Performance Preview

**Version 0.1.0** · Native desktop application built with Python and PySide6.

MONITOR includes a native PySide6 preview and a separate React/Vite preview used by Figma Make. Both simulate CPU, memory, and storage readings. Neither connects to the [existing FastAPI backend](../backend/README.md); its [API contract](../backend/API_CONTRACT.md) remains the reference for a future live-data integration.

![Dark dashboard with CPU, memory, storage, insights, and activity](screenshots/dashboard-dark.png)

[Light dashboard](screenshots/dashboard-light.png) · [Light settings](screenshots/settings-light.png)

Screenshots were captured from the running Qt widgets on Linux. The window frame is supplied by the operating system and is not included in the captures.

## Run the web preview

From `frontend/`, with Node.js 22 (22.12 or newer) and pnpm 10:

```sh
pnpm install --frozen-lockfile
pnpm dev
pnpm exec tsc --noEmit
pnpm build
```

The Make preview starts the same Vite app; the native desktop app runs separately.

## Install and run the native preview on Windows 10

Use 64-bit Python 3.11–3.13 and open PowerShell in `frontend/`:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

Replace `-3.12` with your installed Python version if needed. No Node.js toolchain is required. On Linux or macOS, use `python3 -m venv .venv` and `.venv/bin/python` in place of the Windows Python paths.

## Using the preview

- **Overview** shows three resource cards, threshold checks, and the four most recent simulated events.
- **Performance** shows up to 30 samples per resource. A gap means no valid reading was available.
- Use **Refresh** or **F5** to advance the simulation, even when automatic refresh is off. The demo cycles through ordinary readings, separate CPU/memory/storage warning states, and isolated unavailable states.
- **Settings** lets you pause automatic refresh, set its interval (2–60 seconds), and configure independent warning thresholds. A valid reading equal to or above its threshold is a warning. Missing or invalid data is unavailable, never displayed as zero.
- **Dark**, **Light**, and **Follow System Appearance** are available from Settings and the toolbar. System mode follows Qt’s reported color scheme and listens for changes, falling back to Dark when the operating system does not report one. Appearance and monitoring preferences are saved locally via `QSettings`; readings and activity are not saved.
- Manrope and IBM Plex Mono are bundled under their respective [SIL Open Font Licenses](assets/fonts/); the app falls back to the system UI and fixed-width fonts if needed.

## Project structure and backend handoff

| Path | Responsibility |
| --- | --- |
| `main.py` | Launches the native window and loads fonts |
| `monitor/window.py` | Navigation, presentation state, and application wiring |
| `monitor/pages.py`, `monitor/widgets.py` | Views, reflow layouts, icons, and chart widgets |
| `monitor/theme.py`, `monitor/preferences.py` | Theme tokens, QSS, and local settings |
| `monitor/readings.py`, `monitor/warnings.py` | Immutable readings, signal-based ingress, threshold evaluation |
| `monitor/simulation.py` | Mock sequence, seeded preview history, and `QTimer` scheduling |
| `tests/`, `screenshots/` | Model and UI tests, Qt screenshot capture, and supplied captures |

`MonitorWindow` accepts a `ReadingProvider` that returns a `Snapshot`. Its `read()` method runs on the GUI thread and must return immediately; for a future I/O or worker-thread provider, disable polling and connect Qt signals to `DataManager.publish(snapshot)`, `update_cpu(reading)`, `update_ram(reading)`, or `update_disk(reading)` using queued delivery. Charts and cards subscribe to the same `updated(snapshot, keys)` signal. Supply CPU percent with `Reading(percent=…)`, or memory and disk quantities in GB with `Reading.capacity(used, total)`; set `available=False` to mark an individual reading unavailable.

## Verification

With dependencies installed, run these with the virtual environment’s Python:

```sh
python -m unittest discover -s tests -v
python -m tests.capture_screenshots
```

The tests exercise the actual Qt widgets offscreen, including manual and timed updates, theme synchronization, independent warnings and unavailable values, and three layout widths. For native Windows acceptance, run `main.py` on Windows 10 and check the title bar, resizing at your display scale, and appearance changes in System mode.

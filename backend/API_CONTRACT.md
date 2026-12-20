# Frontend Integration API Contract

Base URL (local development): `http://127.0.0.1:8000`

WebSocket URL: `ws://127.0.0.1:8000/ws/metrics`

CORS is pre-configured for common local frontend dev servers (`localhost:3000`, `localhost:5173`, `localhost:5500`, and `file://` origin `"null"`). Add any custom origin via `PCD_CORS_ORIGINS` in `backend/.env`.

## Endpoints

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/` | Service discovery links |
| `GET` | `/api/v1/health` | Health status, collector state, active WS clients |
| `GET` | `/api/v1/metrics` | Full snapshot (`cpu`, `memory`, `disk`, `system`, `warnings`). Query: `?refresh=true` to force an immediate read. |
| `GET` | `/api/v1/metrics/cpu` | CPU usage, per-core %, core counts, frequency |
| `GET` | `/api/v1/metrics/memory` | RAM & swap usage (bytes, GB, %) |
| `GET` | `/api/v1/metrics/disk` | Primary disk usage & partition list |
| `GET` | `/api/v1/metrics/system` | Hostname, OS, architecture, uptime, optional battery |
| `GET` | `/api/v1/metrics/warnings` | Active `warning` / `critical` threshold alerts |
| `GET` | `/api/v1/metrics/history?limit=60` | Recent points (oldest → newest) for charts |
| `GET` | `/api/v1/settings` | Current alert thresholds & refresh interval |
| `PATCH` | `/api/v1/settings` | Update thresholds and/or `refresh_interval_seconds` |
| `GET` | `/api/v1/advisories?refresh=false` | Public read-only reference notes scraped from the web (with offline fallback) |
| `WS` | `/ws/metrics` | Pushes a `MetricsSnapshot` JSON message immediately and after every refresh cycle |

## Handling unavailable readings (FR-06)

Every metric object (`cpu`, `memory`, `disk`, `system`, `system.battery`, each disk partition) includes:
- `"status"`: `"available"` or `"unavailable"`
- `"message"`: `null` or a human-readable explanation when unavailable/partial

Always check `status === "available"` before plotting numbers, and display `message` when `status === "unavailable"`.

## Example `GET /api/v1/metrics` response

```json
{
  "timestamp": "2026-12-19T15:30:00Z",
  "refresh_interval_seconds": 2.0,
  "cpu": {
    "status": "available",
    "message": null,
    "usage_percent": 24.5,
    "per_core_percent": [20.0, 29.0],
    "physical_cores": 4,
    "logical_cores": 8,
    "frequency_mhz": 2400.0,
    "max_frequency_mhz": 3600.0,
    "unit": "%"
  },
  "memory": {
    "status": "available",
    "message": null,
    "total_bytes": 17179869184,
    "used_bytes": 8589934592,
    "available_bytes": 8589934592,
    "total_gb": 16.0,
    "used_gb": 8.0,
    "available_gb": 8.0,
    "usage_percent": 50.0,
    "swap_total_gb": 4.0,
    "swap_used_gb": 0.2,
    "swap_percent": 5.0,
    "unit": "GB"
  },
  "disk": {
    "status": "available",
    "message": null,
    "primary_mount": "C:\\",
    "total_gb": 476.0,
    "used_gb": 210.5,
    "free_gb": 265.5,
    "usage_percent": 44.2,
    "partitions": [],
    "unit": "GB"
  },
  "system": {
    "status": "available",
    "hostname": "MY-PC",
    "os_name": "Windows",
    "uptime_human": "2h 14m 5s",
    "battery": { "status": "unavailable", "message": "No battery detected on this system." }
  },
  "warnings": []
}
```

## Example frontend connection (JavaScript)

```js
// Option 1: Live WebSocket stream (recommended)
const ws = new WebSocket("ws://127.0.0.1:8000/ws/metrics");
ws.onmessage = (event) => {
  const snapshot = JSON.parse(event.data);
  console.log("CPU:", snapshot.cpu.usage_percent, "RAM:", snapshot.memory.usage_percent);
};

// Option 2: Simple REST polling
async function loadMetrics() {
  const res = await fetch("http://127.0.0.1:8000/api/v1/metrics");
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}
```

## Standard error format

HTTP `4xx` / `5xx` errors always return JSON matching:

```json
{
  "error": "validation_error",
  "detail": "...",
  "timestamp": "2026-12-19T15:30:00Z"
}
```

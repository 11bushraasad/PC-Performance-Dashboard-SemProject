"""WebSocket endpoint for real-time telemetry streaming to the frontend."""

from __future__ import annotations

import logging

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from pc_dashboard.services import TelemetryService

logger = logging.getLogger(__name__)

router = APIRouter(tags=["WebSocket"])


@router.websocket("/ws/metrics")
async def stream_metrics(websocket: WebSocket) -> None:
    """Push live MetricsSnapshot JSON frames to connected dashboard clients."""
    await websocket.accept()
    telemetry: TelemetryService = websocket.app.state.telemetry_service
    queue = telemetry.subscribe()
    logger.info("WebSocket client connected (active=%d).", telemetry.subscriber_count)

    try:
        # Immediately send the latest snapshot so the UI renders without waiting a full interval.
        initial_snapshot = await telemetry.get_latest_snapshot()
        await websocket.send_json(initial_snapshot.model_dump(mode="json"))

        while True:
            snapshot = await queue.get()
            await websocket.send_json(snapshot.model_dump(mode="json"))
    except WebSocketDisconnect:
        logger.info("WebSocket client disconnected normally.")
    except Exception:  # pragma: no cover - defensive disconnect guard
        logger.warning("WebSocket stream closed unexpectedly.", exc_info=True)
    finally:
        telemetry.unsubscribe(queue)
        logger.info("WebSocket client cleaned up (active=%d).", telemetry.subscriber_count)

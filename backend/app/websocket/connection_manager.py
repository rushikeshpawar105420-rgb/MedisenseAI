"""
WebSocket Connection Manager / Event Bus
=========================================
Phase 4: ConnectionManager — lightweight singleton tracking active
WebSocket connections for /api/doctor/ws/alerts. Left completely
untouched below (same class, same method signatures) so the existing
Doctor alert stream keeps working exactly as before.

Phase 6: EventBus — Redis pub/sub–backed fan-out for the new generalized
/api/events/ws channel (patient_status / instruction / appointment
events). This is the Redis backend the module docstring above used to
call out as a TODO ("For multi-worker setups, replace with a Redis
pub/sub backend") — applied here to the NEW channel rather than retrofit
onto ConnectionManager, since ConnectionManager.broadcast() was never
actually wired up to anything (the alerts socket pushes via its own
per-connection poll loop, not via broadcast()).

Design:
  • publish() is SYNC — uses the blocking `redis` client — because it's
    called directly from existing synchronous `def` route handlers
    (admin.py, doctor.py, nurse.py) without turning them into `async def`.
  • Delivery is ASYNC — one background task per worker process subscribes
    to the Redis channel (via redis.asyncio) and fans each message out to
    that worker's own locally-connected sockets, applying an
    authorization callback registered per connection. This is what
    solves the multi-worker gap: an event published by worker A (e.g. an
    Admin action) reaches clients connected to worker B.
  • If Redis is unreachable, publish() logs and returns rather than
    raising — a pub/sub outage must never break the admit/release/
    instruction endpoints that publish these events as a side effect.
"""

from __future__ import annotations

import asyncio
import json
import logging
from typing import Callable, Dict, List, Optional, Tuple

from fastapi import WebSocket

from app.core.config import settings

logger = logging.getLogger(__name__)


class ConnectionManager:
    """Unchanged from Phase 4 — backs /api/doctor/ws/alerts only."""

    def __init__(self) -> None:
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket) -> None:
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

    async def broadcast(self, message: str) -> None:
        """Push a JSON string to every connected client."""
        dead: List[WebSocket] = []
        for connection in self.active_connections:
            try:
                await connection.send_text(message)
            except Exception:  # noqa: BLE001
                dead.append(connection)
        for d in dead:
            self.disconnect(d)


# ─────────────────────────────────────────────────────────────────────────────
# Phase 6 — Redis pub/sub event bus for /api/events/ws
# ─────────────────────────────────────────────────────────────────────────────

EVENTS_CHANNEL = "medisense:events"


class EventBus:
    """Redis-backed fan-out for cross-dashboard events (Phase 6)."""

    def __init__(self) -> None:
        self._redis_url = settings.REDIS_URL
        self._sync_client = None
        self._async_client = None
        self._pubsub_task: Optional[asyncio.Task] = None
        # id(websocket) -> (websocket, is_authorized(event: dict) -> bool)
        self._connections: Dict[int, Tuple[WebSocket, Callable[[dict], bool]]] = {}

    # ── Publish (sync — safe to call from `def` route handlers) ────────────

    def _get_sync_client(self):
        if self._sync_client is None:
            import redis as redis_sync
            self._sync_client = redis_sync.Redis.from_url(
                self._redis_url, decode_responses=True
            )
        return self._sync_client

    def publish(self, event: dict) -> None:
        try:
            client = self._get_sync_client()
            client.publish(EVENTS_CHANNEL, json.dumps(event))
        except Exception:  # noqa: BLE001
            logger.warning("EventBus.publish failed (Redis unavailable?)", exc_info=True)

    # ── Deliver (async — one subscriber loop per worker process) ───────────

    def register(self, websocket: WebSocket, is_authorized: Callable[[dict], bool]) -> None:
        self._connections[id(websocket)] = (websocket, is_authorized)

    def unregister(self, websocket: WebSocket) -> None:
        self._connections.pop(id(websocket), None)

    async def start(self) -> None:
        """Call once per worker process, on FastAPI startup."""
        if self._pubsub_task is not None:
            return
        self._pubsub_task = asyncio.create_task(self._subscribe_loop())

    async def _subscribe_loop(self) -> None:
        import redis.asyncio as redis_async
        while True:
            try:
                self._async_client = redis_async.Redis.from_url(
                    self._redis_url, decode_responses=True
                )
                pubsub = self._async_client.pubsub()
                await pubsub.subscribe(EVENTS_CHANNEL)
                async for message in pubsub.listen():
                    if message["type"] != "message":
                        continue
                    try:
                        event = json.loads(message["data"])
                    except (TypeError, ValueError):
                        continue
                    await self._fan_out(event)
            except Exception:  # noqa: BLE001
                logger.warning(
                    "EventBus subscribe loop lost its Redis connection; retrying in 5s",
                    exc_info=True,
                )
                await asyncio.sleep(5)

    async def _fan_out(self, event: dict) -> None:
        dead = []
        for conn_id, (websocket, is_authorized) in list(self._connections.items()):
            try:
                if is_authorized(event):
                    await websocket.send_text(json.dumps(event))
            except Exception:  # noqa: BLE001
                dead.append(conn_id)
        for conn_id in dead:
            self._connections.pop(conn_id, None)


# Shared singleton, one per worker process (same pattern as
# `ws_manager = ConnectionManager()` in app/routers/doctor.py).
event_bus = EventBus()
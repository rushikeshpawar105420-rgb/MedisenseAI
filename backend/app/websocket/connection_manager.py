"""
WebSocket Connection Manager
============================
Lightweight singleton that tracks active WebSocket connections.
Thread-safe for asyncio single-process deployments (FastAPI default).
For multi-worker setups, replace with a Redis pub/sub backend.
"""

from __future__ import annotations

from typing import List

from fastapi import WebSocket


class ConnectionManager:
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

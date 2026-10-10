"""
Cross-Dashboard Event Channel
===============================
Phase 6. Generalizes the snapshot + push WebSocket pattern proven by
/api/doctor/ws/alerts (Phase 4) into a single, role-aware channel shared
by the Admin, Doctor, and Nurse dashboards.

Event types delivered here:
  • patient_status — admit/release (Phase 3/7). Published from
    app/routers/admin.py.
  • instruction     — Phase 4/5 instructions table. Published from
    app/routers/doctor.py and app/routers/nurse.py.
  • appointment     — STUB. No producer is wired up yet (Phase 8 isn't
    built). The event shape below is what Phase 8 should publish:
        {"event": "appointment", "patient_id": "<uuid>",
         "recipient_role": null, "data": {...}}
    via `from app.websocket.connection_manager import event_bus` +
    `event_bus.publish({...})`, the same call already used by
    admin.py/doctor.py/nurse.py.

Alerts are NOT duplicated on this channel — /api/doctor/ws/alerts is
untouched and keeps working exactly as before.

Authorization is re-derived per event from the SAME Phase 2 logic used
everywhere else (require_patient_access), called directly as a plain
function rather than a separately computed access check.

Prefix: /api/events
"""

from __future__ import annotations

import json
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect
from sqlalchemy.orm import Session

from app.core.deps import require_patient_access
from app.core.security import decode_access_token, JWTError
from app.db.base import get_db
from app.db.models.user import User, UserRole
from app.repositories.user_repo import UserRepo
from app.websocket.connection_manager import event_bus

router = APIRouter()


def _is_authorized_for_event(event: dict, user: User, db: Session) -> bool:
    """
    Re-derives authorization for one event against one connected user,
    calling require_patient_access() directly as a plain function (its
    Depends()-typed params are just defaults — passing them explicitly
    bypasses FastAPI's DI and runs the exact same Phase 2 logic used by
    every REST route with a {patient_id} path param) and catching the
    HTTPException it raises on denial.
    """
    if user.role == UserRole.ADMIN:
        return True

    patient_id = event.get("patient_id")
    recipient_role = event.get("recipient_role")

    if patient_id:
        try:
            require_patient_access(patient_id=patient_id, current_user=user, db=db)
        except HTTPException:
            return False
        # A patient-scoped event may still carry an explicit recipient_role
        # (e.g. an instruction about a patient, addressed only to NURSE).
        if recipient_role and recipient_role != user.role.value:
            return False
        return True

    if recipient_role:
        return recipient_role == user.role.value

    # No patient_id and no recipient_role => role-agnostic broadcast.
    return True


@router.websocket("/ws")
async def events_ws(
    websocket: WebSocket, token: Optional[str] = None, db: Session = Depends(get_db)
):
    """
    Shared real-time channel for Admin, Doctor and Nurse dashboards.

    Protocol (same shape as /api/doctor/ws/alerts):
      • On connect → {"event": "connected"}. REST endpoints already
        deliver full initial state on page load; this channel only
        pushes deltas as they happen.
      • Push → {"event": "patient_status"|"instruction"|"appointment",
                "patient_id": "..."|null, "recipient_role": "..."|null,
                "data": {...}}
        Only sent to sockets whose owning user passes
        _is_authorized_for_event().

    Auth: JWT passed as ?token=, same as the alerts socket (browsers
    can't set custom headers on a WebSocket handshake).
    """
    if not token:
        await websocket.close(code=4401)
        return
    try:
        payload = decode_access_token(token)
        user = UserRepo(db).get_by_id(payload.get("sub"))
    except JWTError:
        user = None
    if not user or not user.is_active or user.role not in (
        UserRole.NURSE, UserRole.DOCTOR, UserRole.ADMIN
    ):
        await websocket.close(code=4403)
        return

    await websocket.accept()

    def is_authorized(event: dict) -> bool:
        return _is_authorized_for_event(event, user, db)

    event_bus.register(websocket, is_authorized)

    try:
        await websocket.send_text(json.dumps({"event": "connected"}))
        while True:
            # Push-only channel — read (and discard) client frames just to
            # detect disconnects promptly.
            await websocket.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        event_bus.unregister(websocket)
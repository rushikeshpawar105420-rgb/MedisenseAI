"""
main.py  — updated to include the Doctor Dashboard router.
Replace the existing backend/main.py with this file.
No existing routes are changed; the doctor router is simply added.
"""

import asyncio
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers import patients, predictions, alerts
from app.routers import doctor                          # ← NEW
from app.routers import auth                             # ← NEW (JWT auth)
from app.routers import admin                             # ← NEW (Phase 3 Admin Dashboard)
from app.routers import nurse                              # ← NEW (Phase 5 Nurse Dashboard)                           
from app.routers import events                              # ← NEW (Phase 6 Cross-Dashboard Sync)
from app.simulation.seed_patients import seed_real_patients
from app.websocket.connection_manager import event_bus       # ← NEW (Phase 6)

app = FastAPI(
    title="MediSense AI",
    description="ICU Intelligence Platform",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Existing routers (unchanged) ─────────────────────────────────────────────
app.include_router(patients.router,    prefix="/api/patients",    tags=["patients"])
app.include_router(predictions.router, prefix="/api/predictions", tags=["predictions"])
app.include_router(alerts.router,      prefix="/api/alerts",      tags=["alerts"])

# ── Doctor Dashboard router (NEW) ────────────────────────────────────────────
app.include_router(doctor.router,      prefix="/api/doctor",      tags=["doctor"])

# ── Auth router (NEW) ─────────────────────────────────────────────────────────
app.include_router(auth.router,        prefix="/api/auth",        tags=["auth"])

# ── Admin Dashboard router (NEW, Phase 3) ────────────────────────────────────
app.include_router(admin.router,       prefix="/api/admin",       tags=["admin"])

# ── Nurse Dashboard router (NEW, Phase 5) ─────────────────────────────────────
app.include_router(nurse.router,       prefix="/api/nurse",       tags=["nurse"])

# ── Cross-Dashboard Event channel (NEW, Phase 6) ──────────────────────────────
app.include_router(events.router,      prefix="/api/events",      tags=["events"])

@app.on_event("startup")
async def startup():
    seed_real_patients()
    from app.simulation.simulator import replay_loop
    asyncio.create_task(replay_loop())
    await event_bus.start()  # one Redis subscriber loop per worker process


@app.get("/health")
def health():
    return {"status": "ok", "service": "MediSense AI"}

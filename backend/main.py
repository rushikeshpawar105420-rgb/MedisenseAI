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
from app.simulation.seed_patients import seed_real_patients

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


@app.on_event("startup")
async def startup():
    seed_real_patients()
    from app.simulation.simulator import replay_loop
    asyncio.create_task(replay_loop())


@app.get("/health")
def health():
    return {"status": "ok", "service": "MediSense AI"}

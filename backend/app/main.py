import os, logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .db import init_db
from .routers import holdings, events, digests
from . import scheduler

logging.basicConfig(level=logging.INFO)
app = FastAPI(title="NexTrend P1")

app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "http://localhost:3000").split(","),
    allow_credentials=True, allow_methods=["*"], allow_headers=["*"],
)

app.include_router(holdings.router)
app.include_router(events.router)
app.include_router(digests.router)

_sched = None


@app.on_event("startup")
def _startup():
    global _sched
    init_db()
    if os.getenv("ENABLE_SCHEDULER", "1") == "1":
        _sched = scheduler.start()


@app.on_event("shutdown")
def _shutdown():
    if _sched:
        _sched.shutdown(wait=False)


@app.get("/health")
def health():
    return {"status": "ok"}

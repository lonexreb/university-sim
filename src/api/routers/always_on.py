"""Always-on simulation control endpoints."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, HTTPException, Request

from src.api.services.always_on_runner import UNIVERSITY_TYPES

router = APIRouter(prefix="/api/always-on", tags=["always-on"])


def _get_runner(request: Request):
    runner = getattr(request.app.state, "always_on_runner", None)
    if runner is None:
        raise HTTPException(status_code=500, detail="Always-on runner not initialized")
    return runner


@router.post("/start")
async def start_runner(
    request: Request,
    provider: Optional[str] = None,
    interval: Optional[int] = None,
):
    """Start the always-on runner for all 4 universities."""
    runner = _get_runner(request)
    if runner._running:
        raise HTTPException(status_code=409, detail="Runner is already running")
    if provider:
        runner.provider = provider
    if interval is not None:
        runner.step_interval = interval
    await runner.start()
    return {"status": "started", "provider": runner.provider}


@router.post("/stop")
async def stop_runner(request: Request):
    """Stop all running simulations gracefully."""
    runner = _get_runner(request)
    if not runner._running:
        raise HTTPException(status_code=409, detail="Runner is not running")
    await runner.stop()
    return {"status": "stopped"}


@router.get("/status")
async def get_status(request: Request):
    """Get the current state of the always-on runner."""
    runner = _get_runner(request)
    return runner.get_status()


@router.post("/{university_type}/pause")
async def pause_university(request: Request, university_type: str):
    """Pause a single university's simulation loop."""
    if university_type not in UNIVERSITY_TYPES:
        raise HTTPException(status_code=404, detail=f"Unknown university: {university_type}")
    runner = _get_runner(request)
    if not runner.pause_university(university_type):
        raise HTTPException(status_code=400, detail="University not running")
    return {"status": "paused", "university": university_type}


@router.post("/{university_type}/resume")
async def resume_university(request: Request, university_type: str):
    """Resume a paused university's simulation loop."""
    if university_type not in UNIVERSITY_TYPES:
        raise HTTPException(status_code=404, detail=f"Unknown university: {university_type}")
    runner = _get_runner(request)
    if not runner.resume_university(university_type):
        raise HTTPException(status_code=400, detail="University not paused")
    return {"status": "resumed", "university": university_type}

"""FastAPI application factory."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api.config import settings
from src.api.routers import agents, always_on, events_ws, simulations


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: validate Supabase connection
    try:
        from src.api.models.database import get_supabase
        get_supabase()
        print("Supabase client initialized")
    except Exception as e:
        print(f"Warning: Supabase not configured ({e}). API will start but DB operations will fail.")

    # Initialize always-on runner (stored on app.state, started via API or env var)
    from src.api.services.always_on_runner import AlwaysOnRunner
    runner = AlwaysOnRunner(
        provider=settings.always_on_provider,
        step_interval=settings.always_on_interval,
        max_concurrent=settings.always_on_max_concurrent,
    )
    app.state.always_on_runner = runner

    if settings.always_on_auto_start:
        await runner.start()
        print(f"Always-on runner auto-started (provider={settings.always_on_provider})")

    yield

    # Shutdown: stop always-on runner
    if runner._running:
        await runner.stop()
        print("Always-on runner stopped")


def create_app() -> FastAPI:
    app = FastAPI(
        title="University Sim API",
        description="Multi-agent university simulation — Moltbook + Live Dashboard",
        version="0.1.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(agents.router)
    app.include_router(always_on.router)
    app.include_router(simulations.router)
    app.include_router(events_ws.router)

    @app.get("/api/health")
    async def health():
        # Check Supabase connectivity
        supabase_ok = False
        try:
            from src.api.models.database import get_supabase
            client = get_supabase()
            if client:
                supabase_ok = True
        except Exception:
            pass

        # Check always-on runner status
        always_on_info = None
        runner = getattr(app.state, "always_on_runner", None)
        if runner is not None:
            always_on_info = {
                "running": runner._running,
                "provider": settings.always_on_provider,
            }

        return {
            "status": "ok",
            "supabase": supabase_ok,
            "always_on": always_on_info,
        }

    return app


app = create_app()

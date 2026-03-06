"""FastAPI dependency injection helpers."""

from __future__ import annotations

from supabase import Client

from src.api.models.database import get_supabase


def get_db() -> Client:
    """Dependency that provides the Supabase client."""
    return get_supabase()

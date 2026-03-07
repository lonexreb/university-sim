"""Configuration loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    supabase_url: str = os.getenv("SUPABASE_URL", "")
    supabase_anon_key: str = os.getenv("SUPABASE_ANON_KEY", "")
    supabase_service_role_key: str = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")
    always_on_provider: str = os.getenv("ALWAYS_ON_PROVIDER", "gemini")
    always_on_interval: int = int(os.getenv("ALWAYS_ON_INTERVAL", "60"))
    always_on_auto_start: bool = os.getenv("ALWAYS_ON", "").lower() in ("true", "1", "yes")
    always_on_max_concurrent: int = int(os.getenv("ALWAYS_ON_MAX_CONCURRENT", "2"))
    port: int = int(os.getenv("PORT", "8000"))
    cors_origins: list[str] | None = None

    def __post_init__(self):
        if self.cors_origins is None:
            origins = [
                "http://localhost:3000",
                "http://127.0.0.1:3000",
            ]
            # Allow Vercel frontend URLs
            extra = os.getenv("CORS_ORIGINS", "")
            if extra:
                origins.extend([o.strip() for o in extra.split(",") if o.strip()])
            object.__setattr__(self, "cors_origins", origins)


settings = Settings()

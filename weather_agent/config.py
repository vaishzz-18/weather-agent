"""Local configuration."""
import os
from collections.abc import Mapping
from dataclasses import dataclass, field

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    api_key: str = field(repr=False)
    model: str

    @classmethod
    def load(cls, secrets: Mapping[str, str] | None = None) -> "Settings":
        load_dotenv()
        secrets = secrets or {}
        key = (os.getenv("GEMINI_API_KEY", "").strip() or secrets.get("GEMINI_API_KEY", "").strip())
        if not key:
            raise ValueError("Set GEMINI_API_KEY in your local .env file or environment.")
        model = os.getenv("GEMINI_MODEL", "").strip() or secrets.get("GEMINI_MODEL", "").strip()
        return cls(key, model or "gemini-3.8-flash")

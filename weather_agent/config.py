"""Local configuration."""
import os
from dataclasses import dataclass, field

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    api_key: str = field(repr=False)
    model: str

    @classmethod
    def load(cls) -> "Settings":
        load_dotenv()
        key = os.getenv("GEMINI_API_KEY", "").strip()
        if not key:
            raise ValueError("Set GEMINI_API_KEY in your local .env file or environment.")
        return cls(key, os.getenv("GEMINI_MODEL", "").strip() or "gemini-3.8-flash")

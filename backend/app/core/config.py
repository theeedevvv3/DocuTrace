import json
import secrets
from pathlib import Path
from typing import List, Union

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


_INSECURE_PLACEHOLDER_PREFIXES = ("replace_with_", "change_me", "your_", "dev-secret", "example")
_KNOWN_EXAMPLE_ENCRYPTION_KEYS = {
    "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef",
    "0" * 64,
}


class Settings(BaseSettings):
    PROJECT_NAME: str = "DocuTrace"
    PROJECT_DESCRIPTION: str = "AI-Powered Business Document Intelligence Platform"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True

    # Server Configuration
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # CORS
    BACKEND_CORS_ORIGINS: Union[str, List[str]] = [
        "http://localhost:5173",
        "http://localhost:3000",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:3000",
    ]

    @field_validator("BACKEND_CORS_ORIGINS", mode="after")
    @classmethod
    def assemble_cors_origins(cls, v: Union[str, List[str]]) -> List[str]:
        if isinstance(v, str):
            if v.startswith("[") and v.endswith("]"):
                try:
                    parsed = json.loads(v)
                    if isinstance(parsed, list):
                        return [str(i).strip() for i in parsed if str(i).strip()]
                except json.JSONDecodeError:
                    pass
            return [i.strip() for i in v.split(",") if i.strip()]
        elif isinstance(v, list):
            return [str(i).strip() for i in v if str(i).strip()]
        return []

    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///./docutrace.db"
    MONGODB_URI: str = ""

    # JWT Authentication (explicitly required in production; ephemeral CSPRNG in local dev/test)
    JWT_ACCESS_SECRET: str = ""
    JWT_REFRESH_SECRET: str = ""
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Field Encryption (AES-256: 64 hex characters)
    ENCRYPTION_KEY: str = ""

    @model_validator(mode="after")
    def validate_security_settings(self) -> "Settings":
        is_prod = self.ENVIRONMENT.strip().lower() in {"production", "prod"}

        if is_prod:
            if self.DEBUG:
                raise ValueError("DEBUG must be False in production")
            if "*" in self.BACKEND_CORS_ORIGINS:
                raise ValueError("Wildcard CORS origins are not allowed in production")
            for name, secret_val in (
                ("JWT_ACCESS_SECRET", self.JWT_ACCESS_SECRET),
                ("JWT_REFRESH_SECRET", self.JWT_REFRESH_SECRET),
            ):
                if len(secret_val) < 32 or secret_val.lower().startswith(_INSECURE_PLACEHOLDER_PREFIXES):
                    raise ValueError(f"{name} must be a strong, non-placeholder secret (>= 32 chars) in production")
            if self.JWT_ACCESS_SECRET == self.JWT_REFRESH_SECRET:
                raise ValueError("JWT_ACCESS_SECRET and JWT_REFRESH_SECRET must differ")
            if (
                len(self.ENCRYPTION_KEY) != 64
                or self.ENCRYPTION_KEY.lower() in _KNOWN_EXAMPLE_ENCRYPTION_KEYS
            ):
                raise ValueError("ENCRYPTION_KEY must be an explicit 64-hex-char key in production")
            try:
                bytes.fromhex(self.ENCRYPTION_KEY)
            except ValueError as exc:
                raise ValueError("ENCRYPTION_KEY must contain valid hexadecimal characters") from exc
        else:
            if not self.JWT_ACCESS_SECRET:
                self.JWT_ACCESS_SECRET = secrets.token_urlsafe(48)
            if not self.JWT_REFRESH_SECRET:
                self.JWT_REFRESH_SECRET = secrets.token_urlsafe(48)
            if self.JWT_ACCESS_SECRET == self.JWT_REFRESH_SECRET:
                raise ValueError("JWT_ACCESS_SECRET and JWT_REFRESH_SECRET must differ")
            if not self.ENCRYPTION_KEY:
                self.ENCRYPTION_KEY = secrets.token_hex(32)
            elif len(self.ENCRYPTION_KEY) != 64:
                raise ValueError("ENCRYPTION_KEY must be 64 hexadecimal characters")
            else:
                bytes.fromhex(self.ENCRYPTION_KEY)

        return self

    # File Storage
    UPLOAD_DIR: str = "./storage/uploads"
    MAX_UPLOAD_SIZE_MB: int = 25
    ALLOWED_EXTENSIONS: List[str] = [".pdf", ".png", ".jpg", ".jpeg", ".docx"]

    # AI / LLM Configuration
    LLM_PROVIDER: str = "gemini"
    GEMINI_API_KEY: str = ""
    OPENAI_API_KEY: str = ""
    EMBEDDING_MODEL: str = "text-embedding-004"

    # Sentry & Logging
    SENTRY_DSN: str = ""
    LOG_LEVEL: str = "INFO"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="allow",
    )

settings = Settings()

# Ensure upload directory exists
upload_path = Path(settings.UPLOAD_DIR)
upload_path.mkdir(parents=True, exist_ok=True)

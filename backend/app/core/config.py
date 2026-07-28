"""
Configuración central de la aplicación.
Todas las variables de entorno se leen desde .env via pydantic-settings.
"""
from pydantic_settings import BaseSettings
from pydantic import AnyHttpUrl
from typing import List
import json


class Settings(BaseSettings):
    # ── Base de datos ─────────────────────────────────────────────────────────
    DATABASE_URL: str = "mysql+pymysql://lombricero:password@localhost:3306/lombricero_db"

    # ── Seguridad JWT ─────────────────────────────────────────────────────────
    SECRET_KEY: str = "cambia_esto_en_produccion"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 43200   # 30 días
    REFRESH_TOKEN_EXPIRE_DAYS: int = 90

    # ── Redis / Celery ────────────────────────────────────────────────────────
    REDIS_URL: str = "redis://localhost:6379/0"
    CELERY_BROKER_URL: str = "redis://localhost:6379/0"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/1"

    # ── IA Vision API ─────────────────────────────────────────────────────────
    ANTHROPIC_API_KEY: str = ""

    # ── Configuración operativa ───────────────────────────────────────────────
    FACTOR_CO2_KG_POR_KG_RESIDUO: float = 0.43
    ALERTA_DIAS_AMARILLO: int = 2
    ALERTA_DIAS_ROJO: int = 5
    ALERTA_DIAS_NOTIFICACION: int = 4

    # ── CORS ──────────────────────────────────────────────────────────────────
    FRONTEND_URL: str = "http://localhost:5173"
    ALLOWED_ORIGINS: str = '["http://localhost:5173"]'

    # ── Entorno ───────────────────────────────────────────────────────────────
    ENVIRONMENT: str = "development"
    DEBUG: bool = True

    def get_allowed_origins(self) -> List[str]:
        """Parsea la lista de orígenes permitidos desde JSON string."""
        try:
            return json.loads(self.ALLOWED_ORIGINS)
        except (json.JSONDecodeError, TypeError):
            return [self.FRONTEND_URL]

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()

"""
Configuración de SQLAlchemy y sesión de base de datos.
Se usa como dependencia de FastAPI via get_db().
Soporta SQLite (desarrollo local) y MySQL (producción) automáticamente.
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from sqlalchemy.pool import QueuePool, StaticPool
from app.core.config import settings

_is_sqlite = settings.DATABASE_URL.startswith("sqlite")

if _is_sqlite:
    # SQLite: sin pool de conexiones, hilo único habilitado para FastAPI
    engine = create_engine(
        settings.DATABASE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        echo=settings.DEBUG,
    )
else:
    # MySQL / PostgreSQL: pool de conexiones optimizado para VPS pequeño
    engine = create_engine(
        settings.DATABASE_URL,
        poolclass=QueuePool,
        pool_size=5,
        max_overflow=10,
        pool_pre_ping=True,   # verifica conexión antes de usar
        pool_recycle=3600,    # recicla conexiones cada hora
        echo=settings.DEBUG,
    )

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    """Clase base para todos los modelos SQLAlchemy."""
    pass


def get_db():
    """
    Dependencia de FastAPI que provee una sesión de DB por request.
    Garantiza que la sesión se cierra aunque ocurra una excepción.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

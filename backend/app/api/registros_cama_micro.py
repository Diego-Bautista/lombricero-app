"""
API pública para registros de datos de cama del microproductor.
Sin autenticación — identificación solo por uuid generado en el cliente.
"""
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter
from pydantic import BaseModel, Field
from sqlalchemy import Column, String, Float, DateTime, Integer

from app.core.database import Base, engine, SessionLocal  # type: ignore[attr-defined]

router = APIRouter(tags=["Microproductor"])


# ── Modelo ─────────────────────────────────────────────────────────────────

class RegistroCamaDB(Base):
    __tablename__ = "registros_cama_micro"

    id          = Column(Integer, primary_key=True, autoincrement=True)
    uuid        = Column(String(36), unique=True, nullable=False, index=True)
    nombre      = Column(String(100), nullable=False, default="Cama 1")
    fecha       = Column(String(10), nullable=False)   # YYYY-MM-DD
    biomasa_g   = Column(Float, nullable=False)
    humedad     = Column(String(10), nullable=False)   # seca | bien | mojada
    temperatura_c = Column(Float, nullable=False)
    ph          = Column(Float, nullable=False)
    alimento_g  = Column(Float, nullable=False)
    abono_kg    = Column(Float, nullable=False)
    lixiviado_l = Column(Float, nullable=False)
    notas       = Column(String(500), nullable=True)
    creado_en   = Column(DateTime, default=lambda: datetime.now(timezone.utc))


with engine.begin() as conn:
    Base.metadata.create_all(bind=engine, tables=[RegistroCamaDB.__table__])


# ── Schemas ────────────────────────────────────────────────────────────────

class RegistroCamaIn(BaseModel):
    uuid:          str   = Field(..., description="UUID v4 generado en el cliente")
    nombre:        str   = "Cama 1"
    fecha:         str
    biomasa_g:     float
    humedad:       str   = Field(..., pattern="^(seca|bien|mojada)$")
    temperatura_c: float
    ph:            float
    alimento_g:    float
    abono_kg:      float
    lixiviado_l:   float
    notas:         Optional[str] = None


class RegistroCamaOut(BaseModel):
    uuid:          str
    nombre:        str
    fecha:         str
    biomasa_g:     float
    humedad:       str
    temperatura_c: float
    ph:            float
    alimento_g:    float
    abono_kg:      float
    lixiviado_l:   float
    notas:         Optional[str]
    creado_en:     datetime

    model_config = {"from_attributes": True}


# ── Endpoints ──────────────────────────────────────────────────────────────

@router.post("/registros-cama/", response_model=RegistroCamaOut, status_code=201)
def crear_registro(payload: RegistroCamaIn):
    """Recibe un registro de cama offline. Upsert idempotente por uuid."""
    db = SessionLocal()
    try:
        existente = db.query(RegistroCamaDB).filter_by(uuid=payload.uuid).first()
        if existente:
            return existente
        nuevo = RegistroCamaDB(**payload.model_dump())
        db.add(nuevo)
        db.commit()
        db.refresh(nuevo)
        return nuevo
    finally:
        db.close()


@router.post("/registros-cama/sync", response_model=list[RegistroCamaOut])
def sync_registros(payload: list[RegistroCamaIn]):
    """Upsert en lote — idempotente. El cliente envía todo lo pendiente."""
    db = SessionLocal()
    try:
        resultado = []
        for item in payload:
            existente = db.query(RegistroCamaDB).filter_by(uuid=item.uuid).first()
            if not existente:
                nuevo = RegistroCamaDB(**item.model_dump())
                db.add(nuevo)
                resultado.append(nuevo)
            else:
                resultado.append(existente)
        db.commit()
        return resultado
    finally:
        db.close()


@router.get("/registros-cama/", response_model=list[RegistroCamaOut])
def listar_registros(skip: int = 0, limit: int = 500):
    """Lista de registros de cama — para el coordinador."""
    db = SessionLocal()
    try:
        return (
            db.query(RegistroCamaDB)
            .order_by(RegistroCamaDB.creado_en.desc())
            .offset(skip).limit(limit).all()
        )
    finally:
        db.close()

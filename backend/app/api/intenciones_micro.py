"""
API pública para intenciones de venta/compra del microproductor.
Sin autenticación — identificación solo por uuid generado en el cliente.
"""
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter
from pydantic import BaseModel, Field
from sqlalchemy import Column, String, Float, Boolean, DateTime, Integer, text

from app.core.database import Base, engine, SessionLocal  # type: ignore[attr-defined]

router = APIRouter(tags=["Microproductor"])


# ── Modelo ─────────────────────────────────────────────────────────────────

class IntencionDB(Base):
    __tablename__ = "intenciones_micro"

    id = Column(Integer, primary_key=True, autoincrement=True)
    uuid = Column(String(36), unique=True, nullable=False, index=True)
    accion = Column(String(10), nullable=False)       # vender | comprar
    producto_id = Column(String(50), nullable=False)
    producto_nombre = Column(String(120), nullable=False)
    cantidad = Column(Float, nullable=True)
    unidad = Column(String(20), nullable=False)
    seguro = Column(Boolean, default=True)
    estado = Column(String(20), default="recibida")
    creado_en = Column(DateTime, default=lambda: datetime.now(timezone.utc))


# Crear tabla si no existe
with engine.begin() as conn:
    Base.metadata.create_all(bind=engine, tables=[IntencionDB.__table__])


# ── Schemas ────────────────────────────────────────────────────────────────

class IntencionIn(BaseModel):
    uuid: str = Field(..., description="UUID v4 generado en el cliente")
    accion: str = Field(..., pattern="^(vender|comprar)$")
    producto_id: str
    producto_nombre: str
    cantidad: Optional[float] = None
    unidad: str
    seguro: bool = True


class IntencionOut(BaseModel):
    uuid: str
    accion: str
    producto_nombre: str
    cantidad: Optional[float]
    unidad: str
    seguro: bool
    estado: str
    creado_en: datetime

    model_config = {"from_attributes": True}


# ── Endpoints ──────────────────────────────────────────────────────────────

@router.post("/intenciones/", response_model=IntencionOut, status_code=201)
def crear_intencion(payload: IntencionIn):
    """Recibe una intención offline. Upsert idempotente por uuid."""
    db = SessionLocal()
    try:
        existente = db.query(IntencionDB).filter_by(uuid=payload.uuid).first()
        if existente:
            return existente

        nueva = IntencionDB(**payload.model_dump(), estado="recibida")
        db.add(nueva)
        db.commit()
        db.refresh(nueva)
        return nueva
    finally:
        db.close()


@router.post("/sync", response_model=list[IntencionOut])
def sync_intenciones(payload: list[IntencionIn]):
    """Upsert en lote — idempotente. El cliente envía todo lo pendiente."""
    db = SessionLocal()
    try:
        resultado = []
        for item in payload:
            existente = db.query(IntencionDB).filter_by(uuid=item.uuid).first()
            if not existente:
                nueva = IntencionDB(**item.model_dump(), estado="recibida")
                db.add(nueva)
                resultado.append(nueva)
            else:
                resultado.append(existente)
        db.commit()
        return resultado
    finally:
        db.close()


@router.get("/intenciones/", response_model=list[IntencionOut])
def listar_intenciones(skip: int = 0, limit: int = 200):
    """Lista de intenciones — para el coordinador (Diego)."""
    db = SessionLocal()
    try:
        return db.query(IntencionDB).order_by(IntencionDB.creado_en.desc()).offset(skip).limit(limit).all()
    finally:
        db.close()

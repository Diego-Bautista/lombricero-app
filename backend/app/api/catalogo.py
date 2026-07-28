"""
Catálogos del sistema — especies de lombriz y materiales orgánicos.

Endpoints de solo lectura usados por:
  - El wizard de reporte (M1): sugerir materiales al registrar alimentación
  - Alta de unidades (M2): seleccionar especie
  - Panel técnico (M3): ver rangos óptimos de la especie asignada

Todos los datos del catálogo tienen fuente bibliográfica explícita.
"""
from typing import Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from sqlalchemy import func

from app.api.deps import CurrentUser, DbSession
from app.models.catalogo import EspecieLombriz, Material, ConfiguracionSistema

router = APIRouter(prefix="/catalogo", tags=["Catálogo"])


# ── Schemas ───────────────────────────────────────────────────────────────────

class EspecieLombrizDetalle(BaseModel):
    id: int
    nombre_cientifico: str
    nombre_comun: str
    temperatura_optima_min_c: float
    temperatura_optima_max_c: float
    temperatura_critica_max_c: Optional[float]
    ph_optimo_min: float
    ph_optimo_max: float
    descripcion: Optional[str]

    model_config = {"from_attributes": True}


class MaterialDetalle(BaseModel):
    id: int
    nombre: str
    tipo: str
    porcentaje_nitrogeno: Optional[float]
    porcentaje_carbono: Optional[float]
    ratio_cn: Optional[float]
    densidad_kg_m3: Optional[float]
    descripcion: Optional[str]

    model_config = {"from_attributes": True}


class ConfiguracionItem(BaseModel):
    clave: str
    valor: str
    tipo: str
    descripcion: Optional[str]

    model_config = {"from_attributes": True}


# ── Endpoints ─────────────────────────────────────────────────────────────────

@router.get("/especies", response_model=list[EspecieLombrizDetalle])
def listar_especies(db: DbSession, _: CurrentUser):
    """
    Especies de lombriz disponibles en el sistema.

    Datos basados en:
    - Edwards & Arancon (2022) Biology and Ecology of Earthworms
    - Malewski et al. (2025) Applied Sciences 15, 6597
    """
    return db.query(EspecieLombriz).order_by(EspecieLombriz.nombre_comun).all()


@router.get("/especies/{especie_id}", response_model=EspecieLombrizDetalle)
def obtener_especie(especie_id: int, db: DbSession, _: CurrentUser):
    """Detalle de una especie con rangos óptimos de temperatura y pH."""
    esp = db.query(EspecieLombriz).filter(EspecieLombriz.id == especie_id).first()
    if not esp:
        raise HTTPException(status_code=404, detail="Especie no encontrada.")
    return esp


@router.get("/materiales", response_model=list[MaterialDetalle])
def listar_materiales(
    db: DbSession,
    _: CurrentUser,
    tipo: Optional[str] = None,
):
    """
    Materiales orgánicos para alimentación de las lombrices.

    Tipos disponibles: nitrogeno, carbono, mixto, compost.

    Datos basados en:
    Edwards et al. (2010) Vermiculture Technology, Tabla 2.1
    """
    q = db.query(Material)
    if tipo:
        q = q.filter(Material.tipo == tipo)
    return q.order_by(Material.nombre).all()


@router.get("/materiales/{material_id}", response_model=MaterialDetalle)
def obtener_material(material_id: int, db: DbSession, _: CurrentUser):
    """Detalle de un material con ratios C:N para mezclas."""
    m = db.query(Material).filter(Material.id == material_id).first()
    if not m:
        raise HTTPException(status_code=404, detail="Material no encontrado.")
    return m


@router.get("/configuracion", response_model=list[ConfiguracionItem])
def listar_configuracion(db: DbSession, _: CurrentUser):
    """
    Parámetros de configuración del sistema visibles para admin/técnico.
    Incluye umbrales de alerta, factor CO₂, versión de la app.
    """
    return (
        db.query(ConfiguracionSistema)
        .order_by(ConfiguracionSistema.clave)
        .all()
    )


@router.get("/configuracion/{clave}", response_model=ConfiguracionItem)
def obtener_configuracion(clave: str, db: DbSession, _: CurrentUser):
    """Obtiene un parámetro de configuración por su clave."""
    cfg = db.query(ConfiguracionSistema).filter(
        ConfiguracionSistema.clave == clave
    ).first()
    if not cfg:
        raise HTTPException(status_code=404, detail=f"Configuración '{clave}' no encontrada.")
    return cfg

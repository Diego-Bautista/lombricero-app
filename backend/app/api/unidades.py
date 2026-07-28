"""
M2 — Gestión de Unidades de lombricultura urbana.

Roles:
- admin/tecnico: CRUD completo, ver todas las unidades
- productor:     ver sus propias unidades, actualizar observaciones
- comprador:     sin acceso
"""
from datetime import date, datetime
from typing import Optional
from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.api.deps import (
    CurrentUser, TecnicoOAdmin, AdminUser, DbSession
)
from app.models.unidad import Unidad, TipoPunto, EstadoUnidad, SemaforoActividad
from app.models.usuario import RolUsuario
from app.models.catalogo import EspecieLombriz

router = APIRouter(prefix="/unidades", tags=["M2 — Unidades"])


# ── Schemas ───────────────────────────────────────────────────────────────────

class UnidadCrear(BaseModel):
    codigo: str = Field(..., min_length=3, max_length=30, examples=["UND-001"])
    nombre_punto: str = Field(..., min_length=3, max_length=150)
    tipo_punto: TipoPunto = TipoPunto.otro
    direccion: Optional[str] = None
    latitud: Optional[float] = Field(None, ge=-90, le=90)
    longitud: Optional[float] = Field(None, ge=-180, le=180)
    parroquia: Optional[str] = None
    municipio: Optional[str] = None
    estado_ve: Optional[str] = Field(None, examples=["Yaracuy"])
    # Dimensiones (opcionales — contenedores varían mucho)
    ancho_m: Optional[float] = Field(None, gt=0, le=50)
    largo_m: Optional[float] = Field(None, gt=0, le=50)
    alto_m: Optional[float] = Field(None, gt=0, le=10)
    volumen_m3: Optional[float] = Field(None, gt=0)
    fecha_instalacion: Optional[date] = None
    especie_lombriz_id: Optional[int] = None
    responsable_id: Optional[int] = None
    estado: EstadoUnidad = EstadoUnidad.activa
    observaciones: Optional[str] = None

    @model_validator(mode="after")
    def calcular_volumen(self):
        """Calcula volumen si se dan 3 dimensiones pero no el volumen."""
        if (
            self.ancho_m and self.largo_m and self.alto_m
            and self.volumen_m3 is None
        ):
            self.volumen_m3 = round(self.ancho_m * self.largo_m * self.alto_m, 3)
        return self


class UnidadActualizar(BaseModel):
    """Todos los campos son opcionales para PATCH parcial."""
    nombre_punto: Optional[str] = Field(None, min_length=3, max_length=150)
    tipo_punto: Optional[TipoPunto] = None
    direccion: Optional[str] = None
    latitud: Optional[float] = Field(None, ge=-90, le=90)
    longitud: Optional[float] = Field(None, ge=-180, le=180)
    parroquia: Optional[str] = None
    municipio: Optional[str] = None
    estado_ve: Optional[str] = None
    ancho_m: Optional[float] = Field(None, gt=0)
    largo_m: Optional[float] = Field(None, gt=0)
    alto_m: Optional[float] = Field(None, gt=0)
    volumen_m3: Optional[float] = Field(None, gt=0)
    fecha_instalacion: Optional[date] = None
    especie_lombriz_id: Optional[int] = None
    responsable_id: Optional[int] = None
    estado: Optional[EstadoUnidad] = None
    observaciones: Optional[str] = None


class EspecieResumen(BaseModel):
    id: int
    nombre_comun: str
    nombre_cientifico: str

    model_config = {"from_attributes": True}


class UnidadResumen(BaseModel):
    """Respuesta compacta para listas."""
    id: int
    codigo: str
    nombre_punto: str
    tipo_punto: TipoPunto
    municipio: Optional[str]
    estado: EstadoUnidad
    semaforo: SemaforoActividad
    dias_sin_reporte: int
    fecha_ultimo_reporte: Optional[datetime]
    responsable_nombre: Optional[str] = None
    especie_nombre: Optional[str] = None

    model_config = {"from_attributes": True}


class UnidadDetalle(UnidadResumen):
    """Respuesta completa con todos los campos."""
    direccion: Optional[str]
    latitud: Optional[float]
    longitud: Optional[float]
    parroquia: Optional[str]
    estado_ve: Optional[str]
    ancho_m: Optional[float]
    largo_m: Optional[float]
    alto_m: Optional[float]
    volumen_m3: Optional[float]
    fecha_instalacion: Optional[date]
    especie_lombriz_id: Optional[int]
    responsable_id: Optional[int]
    observaciones: Optional[str]
    fecha_creacion: datetime
    fecha_modificacion: datetime

    model_config = {"from_attributes": True}


class ResumenSemaforos(BaseModel):
    verde: int
    amarillo: int
    rojo: int
    total: int


# ── Helpers ───────────────────────────────────────────────────────────────────

def _enriquecer_unidad(u: Unidad) -> dict:
    """Añade campos calculados para los schemas de respuesta."""
    data = {
        "id": u.id,
        "codigo": u.codigo,
        "nombre_punto": u.nombre_punto,
        "tipo_punto": u.tipo_punto,
        "direccion": u.direccion,
        "latitud": float(u.latitud) if u.latitud else None,
        "longitud": float(u.longitud) if u.longitud else None,
        "parroquia": u.parroquia,
        "municipio": u.municipio,
        "estado_ve": u.estado_ve,
        "ancho_m": float(u.ancho_m) if u.ancho_m else None,
        "largo_m": float(u.largo_m) if u.largo_m else None,
        "alto_m": float(u.alto_m) if u.alto_m else None,
        "volumen_m3": float(u.volumen_m3) if u.volumen_m3 else None,
        "fecha_instalacion": u.fecha_instalacion,
        "especie_lombriz_id": u.especie_lombriz_id,
        "responsable_id": u.responsable_id,
        "estado": u.estado,
        "semaforo": u.semaforo,
        "dias_sin_reporte": u.dias_sin_reporte,
        "fecha_ultimo_reporte": u.fecha_ultimo_reporte,
        "observaciones": u.observaciones,
        "fecha_creacion": u.fecha_creacion,
        "fecha_modificacion": u.fecha_modificacion,
        "responsable_nombre": u.responsable.nombre if u.responsable else None,
        "especie_nombre": u.especie_lombriz.nombre_comun if u.especie_lombriz else None,
    }
    return data


def _verificar_acceso_unidad(unidad: Unidad, usuario) -> None:
    """
    Un productor solo puede ver/editar sus propias unidades.
    Técnico/Admin pueden ver todas.
    """
    if usuario.rol == RolUsuario.productor and unidad.responsable_id != usuario.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes acceso a esta unidad.",
        )


# ── Endpoints ─────────────────────────────────────────────────────────────────

@router.get("/", response_model=list[UnidadResumen])
def listar_unidades(
    db: DbSession,
    usuario: CurrentUser,
    estado: Optional[EstadoUnidad] = None,
    semaforo: Optional[SemaforoActividad] = None,
    tipo_punto: Optional[TipoPunto] = None,
    municipio: Optional[str] = None,
    responsable_id: Optional[int] = None,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
):
    """
    Lista unidades con filtros opcionales.

    - **Admin/Técnico**: ven todas las unidades.
    - **Productor**: ve solo sus unidades.
    - Las unidades rojas aparecen primero (orden por urgencia).
    """
    q = db.query(Unidad).options(
        selectinload(Unidad.responsable),
        selectinload(Unidad.especie_lombriz),
    )

    # Restricción por rol
    if usuario.rol == RolUsuario.productor:
        q = q.filter(Unidad.responsable_id == usuario.id)
    elif responsable_id:
        q = q.filter(Unidad.responsable_id == responsable_id)

    # Filtros opcionales
    if estado:
        q = q.filter(Unidad.estado == estado)
    if semaforo:
        q = q.filter(Unidad.semaforo == semaforo)
    if tipo_punto:
        q = q.filter(Unidad.tipo_punto == tipo_punto)
    if municipio:
        q = q.filter(Unidad.municipio.ilike(f"%{municipio}%"))

    # Ordenar: rojo > amarillo > verde, luego por días sin reporte desc
    semaforo_order = {
        SemaforoActividad.rojo: 0,
        SemaforoActividad.amarillo: 1,
        SemaforoActividad.verde: 2,
    }
    from sqlalchemy import case
    q = q.order_by(
        case(
            {SemaforoActividad.rojo: 0, SemaforoActividad.amarillo: 1},
            value=Unidad.semaforo,
            else_=2,
        ),
        Unidad.dias_sin_reporte.desc(),
        Unidad.codigo,
    )

    unidades = q.offset(offset).limit(limit).all()
    return [_enriquecer_unidad(u) for u in unidades]


@router.get("/semaforos", response_model=ResumenSemaforos)
def resumen_semaforos(
    db: DbSession,
    usuario: CurrentUser,
):
    """
    Cuenta de unidades por color de semáforo.
    Util para el dashboard del técnico y el widget de la app.
    """
    q = db.query(Unidad).filter(Unidad.estado == EstadoUnidad.activa)

    if usuario.rol == RolUsuario.productor:
        q = q.filter(Unidad.responsable_id == usuario.id)

    conteos = (
        db.query(Unidad.semaforo, func.count(Unidad.id).label("cnt"))
        .filter(Unidad.estado == EstadoUnidad.activa)
    )
    if usuario.rol == RolUsuario.productor:
        conteos = conteos.filter(Unidad.responsable_id == usuario.id)

    conteos = conteos.group_by(Unidad.semaforo).all()

    resultado = {s.value: 0 for s in SemaforoActividad}
    for semaforo, cnt in conteos:
        resultado[semaforo.value] = cnt

    return {
        "verde": resultado["verde"],
        "amarillo": resultado["amarillo"],
        "rojo": resultado["rojo"],
        "total": sum(resultado.values()),
    }


@router.get("/{unidad_id}", response_model=UnidadDetalle)
def obtener_unidad(
    unidad_id: int,
    db: DbSession,
    usuario: CurrentUser,
):
    """
    Detalle completo de una unidad.
    Productor solo puede ver sus propias unidades.
    """
    unidad = db.query(Unidad).options(
        selectinload(Unidad.responsable),
        selectinload(Unidad.especie_lombriz),
    ).filter(Unidad.id == unidad_id).first()

    if not unidad:
        raise HTTPException(status_code=404, detail="Unidad no encontrada.")

    _verificar_acceso_unidad(unidad, usuario)
    return _enriquecer_unidad(unidad)


@router.post("/", response_model=UnidadDetalle, status_code=status.HTTP_201_CREATED)
def crear_unidad(
    datos: UnidadCrear,
    db: DbSession,
    _: TecnicoOAdmin,
):
    """
    Crea una nueva unidad de lombricultura.
    Requiere rol técnico o admin.
    """
    # Verificar código único
    if db.query(Unidad).filter(Unidad.codigo == datos.codigo.upper()).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Ya existe una unidad con el código '{datos.codigo}'.",
        )

    # Verificar especie si se provee
    if datos.especie_lombriz_id:
        if not db.query(EspecieLombriz).filter(
            EspecieLombriz.id == datos.especie_lombriz_id
        ).first():
            raise HTTPException(status_code=404, detail="Especie de lombriz no encontrada.")

    unidad = Unidad(
        codigo=datos.codigo.upper(),
        nombre_punto=datos.nombre_punto,
        tipo_punto=datos.tipo_punto,
        direccion=datos.direccion,
        latitud=datos.latitud,
        longitud=datos.longitud,
        parroquia=datos.parroquia,
        municipio=datos.municipio,
        estado_ve=datos.estado_ve or "Yaracuy",
        ancho_m=datos.ancho_m,
        largo_m=datos.largo_m,
        alto_m=datos.alto_m,
        volumen_m3=datos.volumen_m3,
        fecha_instalacion=datos.fecha_instalacion,
        especie_lombriz_id=datos.especie_lombriz_id,
        responsable_id=datos.responsable_id,
        estado=datos.estado,
        observaciones=datos.observaciones,
        # Semáforo inicia rojo hasta el primer reporte
        semaforo=SemaforoActividad.rojo,
        dias_sin_reporte=0,
    )
    db.add(unidad)
    db.commit()
    db.refresh(unidad)

    # Reload con relaciones
    unidad = db.query(Unidad).options(
        selectinload(Unidad.responsable),
        selectinload(Unidad.especie_lombriz),
    ).filter(Unidad.id == unidad.id).first()

    return _enriquecer_unidad(unidad)


@router.patch("/{unidad_id}", response_model=UnidadDetalle)
def actualizar_unidad(
    unidad_id: int,
    datos: UnidadActualizar,
    db: DbSession,
    usuario: CurrentUser,
):
    """
    Actualización parcial de una unidad (PATCH).

    - **Admin/Técnico**: pueden cambiar cualquier campo.
    - **Productor**: solo puede actualizar observaciones de sus propias unidades.
    """
    unidad = db.query(Unidad).options(
        selectinload(Unidad.responsable),
        selectinload(Unidad.especie_lombriz),
    ).filter(Unidad.id == unidad_id).first()

    if not unidad:
        raise HTTPException(status_code=404, detail="Unidad no encontrada.")

    _verificar_acceso_unidad(unidad, usuario)

    # Productores solo pueden tocar observaciones
    if usuario.rol == RolUsuario.productor:
        if datos.observaciones is not None:
            unidad.observaciones = datos.observaciones
    else:
        # Técnico/Admin: actualizar todos los campos provistos
        campos = datos.model_dump(exclude_unset=True)
        for campo, valor in campos.items():
            setattr(unidad, campo, valor)

        # Recalcular volumen si cambian dimensiones
        if any(k in campos for k in ("ancho_m", "largo_m", "alto_m")):
            if unidad.ancho_m and unidad.largo_m and unidad.alto_m:
                unidad.volumen_m3 = round(
                    float(unidad.ancho_m) * float(unidad.largo_m) * float(unidad.alto_m), 3
                )

    db.commit()
    db.refresh(unidad)

    # Reload relaciones
    unidad = db.query(Unidad).options(
        selectinload(Unidad.responsable),
        selectinload(Unidad.especie_lombriz),
    ).filter(Unidad.id == unidad.id).first()

    return _enriquecer_unidad(unidad)


@router.delete("/{unidad_id}", status_code=status.HTTP_204_NO_CONTENT)
def desactivar_unidad(
    unidad_id: int,
    db: DbSession,
    _: AdminUser,
):
    """
    Desactiva una unidad (soft delete — no elimina el historial).
    Solo admin puede desactivar.
    """
    unidad = db.query(Unidad).filter(Unidad.id == unidad_id).first()
    if not unidad:
        raise HTTPException(status_code=404, detail="Unidad no encontrada.")

    if unidad.estado == EstadoUnidad.inactiva:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="La unidad ya está inactiva.",
        )

    unidad.estado = EstadoUnidad.inactiva
    db.commit()


@router.get("/{unidad_id}/catalogo-especies", response_model=list[EspecieResumen])
def catalogo_especies(
    db: DbSession,
    _: CurrentUser,
):
    """
    Lista de especies disponibles para asignar a una unidad.
    Accesible para cualquier usuario autenticado.
    """
    from app.models.catalogo import EspecieLombriz
    especies = db.query(EspecieLombriz).order_by(EspecieLombriz.nombre_comun).all()
    return [
        EspecieResumen(
            id=e.id,
            nombre_comun=e.nombre_comun,
            nombre_cientifico=e.nombre_cientifico,
        )
        for e in especies
    ]

"""
M4 — Producción y Comercialización.

Tres flujos de producción diferenciados:
  1. Humus de lombriz (sólido, kg)       → /produccion/humus
  2. Lixiviado (líquido, litros)         → /produccion/lixiviado
  3. Biomasa → Harina de lombriz         → /produccion/biomasa + /produccion/procesamiento

Más:
  - Inventario consolidado               → /produccion/inventario
  - Ventas con trazabilidad              → /ventas

Flujo de biomasa/harina:
  RegistroBiomasa (kg frescos cosechados)
    └─→ RegistroProcesamiento (kg harina = kg_biomasa × rendimiento)
          └─→ Inventario.harina_lombriz actualizado
"""
import uuid
from datetime import date, datetime
from typing import Optional

from fastapi import APIRouter, HTTPException, Query, status, BackgroundTasks
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import func, desc
from sqlalchemy.orm import Session

from app.api.deps import TecnicoOAdmin, CurrentUser, DbSession
from app.models.produccion import (
    RegistroCosecha, RegistroLixiviado, RegistroBiomasa,
    RegistroProcesamiento, Inventario, ProductoInventario, CalidadHumus
)
from app.models.venta import Venta, LineaVenta, EstadoVenta
from app.models.unidad import Unidad
from app.models.usuario import RolUsuario

router = APIRouter(prefix="/produccion", tags=["M4 — Producción"])
router_ventas = APIRouter(prefix="/ventas", tags=["M4 — Ventas"])


# ── Helpers de inventario ─────────────────────────────────────────────────────

def _actualizar_inventario(
    db: Session,
    producto: ProductoInventario,
    delta_cantidad: float,
    unidad_medida: str = "kg",
) -> None:
    """
    Añade (o resta si delta_cantidad < 0) al inventario consolidado.
    Si no existe el registro de inventario para el producto, lo crea.
    """
    inv = db.query(Inventario).filter(
        Inventario.producto == producto,
        Inventario.unidad_id == None,  # noqa: E711 — consolidado
    ).with_for_update().first()

    if not inv:
        inv = Inventario(
            producto=producto,
            unidad_id=None,
            cantidad_disponible=0,
            unidad_medida=unidad_medida,
        )
        db.add(inv)
        db.flush()

    nueva_cantidad = float(inv.cantidad_disponible) + delta_cantidad
    if nueva_cantidad < 0:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                f"Stock insuficiente. Disponible: {float(inv.cantidad_disponible):.2f} "
                f"{inv.unidad_medida}. Intentaste restar {abs(delta_cantidad):.2f}."
            )
        )
    inv.cantidad_disponible = round(nueva_cantidad, 2)


def _generar_lote_codigo(prefijo: str) -> str:
    """Genera código de lote ej: LOTE-HUM-2025-001XY."""
    ahora = datetime.now()
    sufijo = uuid.uuid4().hex[:5].upper()
    return f"LOTE-{prefijo}-{ahora.year}-{ahora.month:02d}{sufijo}"


# ── Schemas ───────────────────────────────────────────────────────────────────

# Humus
class HumusCrear(BaseModel):
    unidad_id: int
    fecha_cosecha: date
    kg_producidos: float = Field(..., gt=0, description="Kg de humus cosechado")
    humedad_pct: Optional[float] = Field(None, ge=0, le=100)
    calidad: Optional[CalidadHumus] = CalidadHumus.estandar
    observaciones: Optional[str] = None
    uuid_cliente: Optional[str] = Field(
        None,
        description="UUID generado en cliente para deduplicación offline"
    )


class HumusResumen(BaseModel):
    id: int
    uuid_cliente: str
    unidad_id: int
    unidad_codigo: str
    fecha_cosecha: date
    kg_producidos: float
    humedad_pct: Optional[float]
    calidad: Optional[CalidadHumus]
    lote_codigo: Optional[str]
    observaciones: Optional[str]
    fecha_registro: datetime

    model_config = {"from_attributes": True}


# Lixiviado
class LixiviadoCrear(BaseModel):
    unidad_id: int
    fecha_recoleccion: date
    litros_producidos: float = Field(..., gt=0)
    dilusion_recomendada: Optional[str] = Field(None, examples=["1:10"])
    observaciones: Optional[str] = None
    uuid_cliente: Optional[str] = None


class LixiviadoResumen(BaseModel):
    id: int
    uuid_cliente: str
    unidad_id: int
    unidad_codigo: str
    fecha_recoleccion: date
    litros_producidos: float
    dilusion_recomendada: Optional[str]
    lote_codigo: Optional[str]
    observaciones: Optional[str]
    fecha_registro: datetime

    model_config = {"from_attributes": True}


# Biomasa
class BiomassCrear(BaseModel):
    unidad_id: int
    fecha_cosecha: date
    kg_biomasa_fresca: float = Field(..., gt=0, description="Kg de lombriz viva cosechada")
    observaciones: Optional[str] = None
    uuid_cliente: Optional[str] = None


class BiomassResumen(BaseModel):
    id: int
    uuid_cliente: str
    unidad_id: int
    unidad_codigo: str
    fecha_cosecha: date
    kg_biomasa_fresca: float
    lote_codigo: Optional[str]
    observaciones: Optional[str]
    tiene_procesamiento: bool = False
    fecha_registro: datetime

    model_config = {"from_attributes": True}


# Procesamiento
class ProcesamientoCrear(BaseModel):
    biomasa_id: int
    fecha_procesamiento: date
    kg_biomasa_entrada: float = Field(..., gt=0)
    kg_harina_salida: float = Field(..., gt=0)
    proteina_pct: Optional[float] = Field(
        None, ge=0, le=100,
        description="% proteína cruda. Eisenia fetida ≈ 60-70% (Ars Pharm 2003)"
    )
    observaciones: Optional[str] = None

    @model_validator(mode="after")
    def harina_no_supera_biomasa(self):
        if self.kg_harina_salida > self.kg_biomasa_entrada:
            raise ValueError(
                "kg_harina_salida no puede superar kg_biomasa_entrada"
            )
        return self


class ProcesamientoResumen(BaseModel):
    id: int
    biomasa_id: int
    fecha_procesamiento: date
    kg_biomasa_entrada: float
    kg_harina_salida: float
    rendimiento_pct: float
    proteina_pct: Optional[float]
    lote_codigo: Optional[str]
    observaciones: Optional[str]
    fecha_registro: datetime

    model_config = {"from_attributes": True}


# Inventario
class InventarioResumen(BaseModel):
    producto: ProductoInventario
    cantidad_disponible: float
    unidad_medida: str
    precio_unitario_actual: Optional[float]
    fecha_actualizacion: datetime

    model_config = {"from_attributes": True}


class PrecioActualizar(BaseModel):
    precio_unitario_bs: float = Field(..., ge=0)


# Ventas
class LineaVentaCrear(BaseModel):
    producto: ProductoInventario
    cantidad: float = Field(..., gt=0)
    unidad_medida: str = "kg"
    precio_unitario_bs: float = Field(..., ge=0)
    lote_codigo: Optional[str] = None
    unidad_origen_id: Optional[int] = None


class VentaCrear(BaseModel):
    comprador_nombre: str = Field(..., min_length=2)
    comprador_telefono: Optional[str] = None
    comprador_id: Optional[int] = None
    fecha_venta: date
    notas: Optional[str] = None
    lineas: list[LineaVentaCrear] = Field(..., min_length=1)


class LineaVentaResumen(BaseModel):
    id: int
    producto: ProductoInventario
    cantidad: float
    unidad_medida: str
    precio_unitario_bs: float
    subtotal_bs: float
    lote_codigo: Optional[str]
    unidad_origen_id: Optional[int]

    model_config = {"from_attributes": True}


class VentaResumen(BaseModel):
    id: int
    numero_comprobante: Optional[str]
    comprador_nombre: str
    comprador_telefono: Optional[str]
    fecha_venta: date
    total_bs: float
    estado: EstadoVenta
    lineas: list[LineaVentaResumen]
    fecha_registro: datetime

    model_config = {"from_attributes": True}


# ── Endpoints: Humus ──────────────────────────────────────────────────────────

@router.post("/humus", response_model=HumusResumen, status_code=201)
def registrar_cosecha_humus(
    datos: HumusCrear,
    db: DbSession,
    usuario: CurrentUser,
):
    """
    Registra una cosecha de humus de lombriz.

    Fuente: Edwards et al. (2010) Vermiculture Technology, Cap. 9.
    Idempotente: si se envía el mismo uuid_cliente, retorna el registro existente.
    """
    # Deduplicación offline
    uid = datos.uuid_cliente or str(uuid.uuid4())
    existente = db.query(RegistroCosecha).filter(
        RegistroCosecha.uuid_cliente == uid
    ).first()
    if existente:
        unidad = db.query(Unidad).filter(Unidad.id == existente.unidad_id).first()
        return _humus_a_resumen(existente, unidad)

    # Verificar unidad
    unidad = db.query(Unidad).filter(Unidad.id == datos.unidad_id).first()
    if not unidad:
        raise HTTPException(status_code=404, detail="Unidad no encontrada.")

    # Productor: solo sus unidades
    if usuario.rol == RolUsuario.productor and unidad.responsable_id != usuario.id:
        raise HTTPException(status_code=403, detail="No tienes acceso a esta unidad.")

    lote = _generar_lote_codigo("HUM")

    cosecha = RegistroCosecha(
        uuid_cliente=uid,
        unidad_id=datos.unidad_id,
        usuario_id=usuario.id,
        fecha_cosecha=datos.fecha_cosecha,
        kg_producidos=datos.kg_producidos,
        humedad_pct=datos.humedad_pct,
        calidad=datos.calidad,
        lote_codigo=lote,
        observaciones=datos.observaciones,
    )
    db.add(cosecha)

    # Actualizar inventario consolidado
    _actualizar_inventario(db, ProductoInventario.humus, datos.kg_producidos)

    db.commit()
    db.refresh(cosecha)

    return _humus_a_resumen(cosecha, unidad)


def _humus_a_resumen(c: RegistroCosecha, unidad: Unidad) -> HumusResumen:
    return HumusResumen(
        id=c.id,
        uuid_cliente=c.uuid_cliente,
        unidad_id=c.unidad_id,
        unidad_codigo=unidad.codigo,
        fecha_cosecha=c.fecha_cosecha,
        kg_producidos=float(c.kg_producidos),
        humedad_pct=float(c.humedad_pct) if c.humedad_pct else None,
        calidad=c.calidad,
        lote_codigo=c.lote_codigo,
        observaciones=c.observaciones,
        fecha_registro=c.fecha_registro,
    )


@router.get("/humus", response_model=list[HumusResumen])
def listar_cosechas_humus(
    db: DbSession,
    usuario: CurrentUser,
    unidad_id: Optional[int] = None,
    desde: Optional[date] = None,
    hasta: Optional[date] = None,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
):
    """Lista cosechas de humus. Productor solo ve sus unidades."""
    q = db.query(RegistroCosecha)
    if usuario.rol == RolUsuario.productor:
        mis_unidades = [
            u.id for u in db.query(Unidad.id)
            .filter(Unidad.responsable_id == usuario.id).all()
        ]
        q = q.filter(RegistroCosecha.unidad_id.in_([u for u in mis_unidades]))
    elif unidad_id:
        q = q.filter(RegistroCosecha.unidad_id == unidad_id)

    if desde:
        q = q.filter(RegistroCosecha.fecha_cosecha >= desde)
    if hasta:
        q = q.filter(RegistroCosecha.fecha_cosecha <= hasta)

    cosechas = q.order_by(desc(RegistroCosecha.fecha_cosecha)).offset(offset).limit(limit).all()

    unidades_map = {
        u.id: u for u in db.query(Unidad).filter(
            Unidad.id.in_([c.unidad_id for c in cosechas])
        ).all()
    }
    return [_humus_a_resumen(c, unidades_map[c.unidad_id]) for c in cosechas]


# ── Endpoints: Lixiviado ──────────────────────────────────────────────────────

@router.post("/lixiviado", response_model=LixiviadoResumen, status_code=201)
def registrar_lixiviado(
    datos: LixiviadoCrear,
    db: DbSession,
    usuario: CurrentUser,
):
    """
    Registra producción de lixiviado (fertilizante líquido).

    Fuente: 15_Lixiviado_de_lombriz.pdf (Literatura/bibliografía).
    Dilución estándar para aplicación foliar: 1:10 (agua:lixiviado).
    Idempotente por uuid_cliente.
    """
    uid = datos.uuid_cliente or str(uuid.uuid4())
    existente = db.query(RegistroLixiviado).filter(
        RegistroLixiviado.uuid_cliente == uid
    ).first()
    if existente:
        unidad = db.query(Unidad).filter(Unidad.id == existente.unidad_id).first()
        return _lixiviado_a_resumen(existente, unidad)

    unidad = db.query(Unidad).filter(Unidad.id == datos.unidad_id).first()
    if not unidad:
        raise HTTPException(status_code=404, detail="Unidad no encontrada.")

    if usuario.rol == RolUsuario.productor and unidad.responsable_id != usuario.id:
        raise HTTPException(status_code=403, detail="No tienes acceso a esta unidad.")

    lote = _generar_lote_codigo("LIX")
    registro = RegistroLixiviado(
        uuid_cliente=uid,
        unidad_id=datos.unidad_id,
        usuario_id=usuario.id,
        fecha_recoleccion=datos.fecha_recoleccion,
        litros_producidos=datos.litros_producidos,
        dilusion_recomendada=datos.dilusion_recomendada or "1:10",
        lote_codigo=lote,
        observaciones=datos.observaciones,
    )
    db.add(registro)
    _actualizar_inventario(
        db, ProductoInventario.lixiviado,
        datos.litros_producidos, unidad_medida="litros"
    )
    db.commit()
    db.refresh(registro)
    return _lixiviado_a_resumen(registro, unidad)


def _lixiviado_a_resumen(r: RegistroLixiviado, unidad: Unidad) -> LixiviadoResumen:
    return LixiviadoResumen(
        id=r.id,
        uuid_cliente=r.uuid_cliente,
        unidad_id=r.unidad_id,
        unidad_codigo=unidad.codigo,
        fecha_recoleccion=r.fecha_recoleccion,
        litros_producidos=float(r.litros_producidos),
        dilusion_recomendada=r.dilusion_recomendada,
        lote_codigo=r.lote_codigo,
        observaciones=r.observaciones,
        fecha_registro=r.fecha_registro,
    )


@router.get("/lixiviado", response_model=list[LixiviadoResumen])
def listar_lixiviado(
    db: DbSession,
    usuario: CurrentUser,
    unidad_id: Optional[int] = None,
    desde: Optional[date] = None,
    hasta: Optional[date] = None,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
):
    """Lista registros de lixiviado."""
    q = db.query(RegistroLixiviado)
    if usuario.rol == RolUsuario.productor:
        mis_ids = [u.id for u in db.query(Unidad.id).filter(
            Unidad.responsable_id == usuario.id).all()]
        q = q.filter(RegistroLixiviado.unidad_id.in_(mis_ids))
    elif unidad_id:
        q = q.filter(RegistroLixiviado.unidad_id == unidad_id)

    if desde:
        q = q.filter(RegistroLixiviado.fecha_recoleccion >= desde)
    if hasta:
        q = q.filter(RegistroLixiviado.fecha_recoleccion <= hasta)

    registros = q.order_by(desc(RegistroLixiviado.fecha_recoleccion)).offset(offset).limit(limit).all()
    unidades_map = {
        u.id: u for u in db.query(Unidad).filter(
            Unidad.id.in_([r.unidad_id for r in registros])
        ).all()
    }
    return [_lixiviado_a_resumen(r, unidades_map[r.unidad_id]) for r in registros]


# ── Endpoints: Biomasa ────────────────────────────────────────────────────────

@router.post("/biomasa", response_model=BiomassResumen, status_code=201)
def registrar_biomasa(
    datos: BiomassCrear,
    db: DbSession,
    usuario: CurrentUser,
):
    """
    Registra cosecha de biomasa fresca (lombriz viva).

    Fuente: harina_lombriz.pdf (Literatura/).
    Rendimiento típico de procesamiento: 20-25% peso seco (Edwards et al. 2010).
    Idempotente por uuid_cliente.
    """
    uid = datos.uuid_cliente or str(uuid.uuid4())
    existente = db.query(RegistroBiomasa).filter(
        RegistroBiomasa.uuid_cliente == uid
    ).first()
    if existente:
        unidad = db.query(Unidad).filter(Unidad.id == existente.unidad_id).first()
        return _biomasa_a_resumen(existente, unidad, db)

    unidad = db.query(Unidad).filter(Unidad.id == datos.unidad_id).first()
    if not unidad:
        raise HTTPException(status_code=404, detail="Unidad no encontrada.")

    if usuario.rol == RolUsuario.productor and unidad.responsable_id != usuario.id:
        raise HTTPException(status_code=403, detail="No tienes acceso a esta unidad.")

    lote = _generar_lote_codigo("BIO")
    registro = RegistroBiomasa(
        uuid_cliente=uid,
        unidad_id=datos.unidad_id,
        usuario_id=usuario.id,
        fecha_cosecha=datos.fecha_cosecha,
        kg_biomasa_fresca=datos.kg_biomasa_fresca,
        lote_codigo=lote,
        observaciones=datos.observaciones,
    )
    db.add(registro)
    _actualizar_inventario(
        db, ProductoInventario.biomasa_fresca, datos.kg_biomasa_fresca
    )
    db.commit()
    db.refresh(registro)
    return _biomasa_a_resumen(registro, unidad, db)


def _biomasa_a_resumen(r: RegistroBiomasa, unidad: Unidad, db: Session) -> BiomassResumen:
    tiene_proc = db.query(RegistroProcesamiento).filter(
        RegistroProcesamiento.biomasa_id == r.id
    ).first() is not None
    return BiomassResumen(
        id=r.id,
        uuid_cliente=r.uuid_cliente,
        unidad_id=r.unidad_id,
        unidad_codigo=unidad.codigo,
        fecha_cosecha=r.fecha_cosecha,
        kg_biomasa_fresca=float(r.kg_biomasa_fresca),
        lote_codigo=r.lote_codigo,
        observaciones=r.observaciones,
        tiene_procesamiento=tiene_proc,
        fecha_registro=r.fecha_registro,
    )


@router.get("/biomasa", response_model=list[BiomassResumen])
def listar_biomasa(
    db: DbSession,
    usuario: CurrentUser,
    unidad_id: Optional[int] = None,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
):
    """Lista registros de biomasa."""
    q = db.query(RegistroBiomasa)
    if usuario.rol == RolUsuario.productor:
        mis_ids = [u.id for u in db.query(Unidad.id).filter(
            Unidad.responsable_id == usuario.id).all()]
        q = q.filter(RegistroBiomasa.unidad_id.in_(mis_ids))
    elif unidad_id:
        q = q.filter(RegistroBiomasa.unidad_id == unidad_id)

    registros = q.order_by(desc(RegistroBiomasa.fecha_cosecha)).offset(offset).limit(limit).all()
    unidades_map = {
        u.id: u for u in db.query(Unidad).filter(
            Unidad.id.in_([r.unidad_id for r in registros])
        ).all()
    }
    return [_biomasa_a_resumen(r, unidades_map[r.unidad_id], db) for r in registros]


# ── Endpoints: Procesamiento a Harina ────────────────────────────────────────

@router.post("/procesamiento", response_model=ProcesamientoResumen, status_code=201)
def registrar_procesamiento(
    datos: ProcesamientoCrear,
    db: DbSession,
    usuario: TecnicoOAdmin,
):
    """
    Registra la transformación de biomasa fresca a harina de lombriz.

    Rendimiento típico: 20-25% sobre biomasa fresca.
    Proteína cruda en Eisenia fetida: 60-70% (Ars Pharmaceutica 2003, 44(1):43-58).

    Solo técnico/admin puede registrar procesamiento.
    """
    # Verificar que la biomasa existe y no tiene procesamiento previo
    biomasa = db.query(RegistroBiomasa).filter(
        RegistroBiomasa.id == datos.biomasa_id
    ).first()
    if not biomasa:
        raise HTTPException(status_code=404, detail="Registro de biomasa no encontrado.")

    if db.query(RegistroProcesamiento).filter(
        RegistroProcesamiento.biomasa_id == datos.biomasa_id
    ).first():
        raise HTTPException(
            status_code=409,
            detail="Esta biomasa ya tiene un registro de procesamiento."
        )

    if datos.kg_biomasa_entrada > float(biomasa.kg_biomasa_fresca):
        raise HTTPException(
            status_code=422,
            detail=(
                f"kg_biomasa_entrada ({datos.kg_biomasa_entrada}) supera "
                f"la biomasa disponible ({float(biomasa.kg_biomasa_fresca):.2f} kg)."
            )
        )

    rendimiento = round((datos.kg_harina_salida / datos.kg_biomasa_entrada) * 100, 2)
    lote = _generar_lote_codigo("HAR")

    procesamiento = RegistroProcesamiento(
        biomasa_id=datos.biomasa_id,
        usuario_id=usuario.id,
        fecha_procesamiento=datos.fecha_procesamiento,
        kg_biomasa_entrada=datos.kg_biomasa_entrada,
        kg_harina_salida=datos.kg_harina_salida,
        rendimiento_pct=rendimiento,
        proteina_pct=datos.proteina_pct,
        lote_codigo=lote,
        observaciones=datos.observaciones,
    )
    db.add(procesamiento)

    # Actualizar inventario: descontar biomasa fresca, sumar harina
    _actualizar_inventario(
        db, ProductoInventario.biomasa_fresca, -datos.kg_biomasa_entrada
    )
    _actualizar_inventario(
        db, ProductoInventario.harina_lombriz, datos.kg_harina_salida
    )

    db.commit()
    db.refresh(procesamiento)

    return ProcesamientoResumen(
        id=procesamiento.id,
        biomasa_id=procesamiento.biomasa_id,
        fecha_procesamiento=procesamiento.fecha_procesamiento,
        kg_biomasa_entrada=float(procesamiento.kg_biomasa_entrada),
        kg_harina_salida=float(procesamiento.kg_harina_salida),
        rendimiento_pct=float(procesamiento.rendimiento_pct),
        proteina_pct=float(procesamiento.proteina_pct) if procesamiento.proteina_pct else None,
        lote_codigo=procesamiento.lote_codigo,
        observaciones=procesamiento.observaciones,
        fecha_registro=procesamiento.fecha_registro,
    )


# ── Endpoints: Inventario ─────────────────────────────────────────────────────

@router.get("/inventario", response_model=list[InventarioResumen])
def listar_inventario(
    db: DbSession,
    _: CurrentUser,
):
    """
    Inventario consolidado de todos los productos disponibles para venta.
    Accesible para cualquier usuario autenticado (compradores también).
    """
    inventarios = (
        db.query(Inventario)
        .filter(Inventario.unidad_id == None)  # noqa: E711
        .order_by(Inventario.producto)
        .all()
    )
    return [
        InventarioResumen(
            producto=inv.producto,
            cantidad_disponible=float(inv.cantidad_disponible),
            unidad_medida=inv.unidad_medida,
            precio_unitario_actual=(
                float(inv.precio_unitario_actual) if inv.precio_unitario_actual else None
            ),
            fecha_actualizacion=inv.fecha_actualizacion,
        )
        for inv in inventarios
    ]


@router.patch("/inventario/{producto}/precio", response_model=InventarioResumen)
def actualizar_precio_inventario(
    producto: ProductoInventario,
    datos: PrecioActualizar,
    db: DbSession,
    _: TecnicoOAdmin,
):
    """Actualiza el precio de venta de un producto en el inventario."""
    inv = db.query(Inventario).filter(
        Inventario.producto == producto,
        Inventario.unidad_id == None,  # noqa: E711
    ).first()

    if not inv:
        raise HTTPException(
            status_code=404,
            detail=f"No hay inventario para el producto '{producto.value}'."
        )

    inv.precio_unitario_actual = datos.precio_unitario_bs
    db.commit()
    db.refresh(inv)

    return InventarioResumen(
        producto=inv.producto,
        cantidad_disponible=float(inv.cantidad_disponible),
        unidad_medida=inv.unidad_medida,
        precio_unitario_actual=float(inv.precio_unitario_actual),
        fecha_actualizacion=inv.fecha_actualizacion,
    )


# ── Endpoints: Ventas ─────────────────────────────────────────────────────────

@router_ventas.post("/", response_model=VentaResumen, status_code=201)
def registrar_venta(
    datos: VentaCrear,
    db: DbSession,
    usuario: CurrentUser,
):
    """
    Registra una venta con trazabilidad completa.

    - Descuenta automáticamente del inventario consolidado.
    - Genera número de comprobante único.
    - El comprador puede ser un usuario registrado o solo nombre+teléfono.

    Fuente de precios: ver /produccion/inventario para precios sugeridos actuales.
    """
    if usuario.rol == RolUsuario.productor:
        raise HTTPException(
            status_code=403,
            detail="Los productores no pueden registrar ventas directamente."
        )

    # Generar número de comprobante
    count = db.query(func.count(Venta.id)).scalar() or 0
    numero_comp = f"COMP-{datetime.now().year}-{(count + 1):05d}"

    total = 0.0
    lineas_obj = []

    for linea in datos.lineas:
        subtotal = round(linea.cantidad * linea.precio_unitario_bs, 2)
        total += subtotal

        # Descontar del inventario
        _actualizar_inventario(
            db, linea.producto, -linea.cantidad,
            unidad_medida=linea.unidad_medida
        )

        lineas_obj.append(LineaVenta(
            producto=linea.producto,
            cantidad=linea.cantidad,
            unidad_medida=linea.unidad_medida,
            precio_unitario_bs=linea.precio_unitario_bs,
            subtotal_bs=subtotal,
            lote_codigo=linea.lote_codigo,
            unidad_origen_id=linea.unidad_origen_id,
        ))

    venta = Venta(
        comprador_id=datos.comprador_id,
        comprador_nombre=datos.comprador_nombre,
        comprador_telefono=datos.comprador_telefono,
        vendedor_id=usuario.id,
        fecha_venta=datos.fecha_venta,
        total_bs=round(total, 2),
        estado=EstadoVenta.completada,
        notas=datos.notas,
        numero_comprobante=numero_comp,
        lineas=lineas_obj,
    )
    db.add(venta)
    db.commit()
    db.refresh(venta)

    return _venta_a_resumen(venta)


def _venta_a_resumen(v: Venta) -> VentaResumen:
    return VentaResumen(
        id=v.id,
        numero_comprobante=v.numero_comprobante,
        comprador_nombre=v.comprador_nombre,
        comprador_telefono=v.comprador_telefono,
        fecha_venta=v.fecha_venta,
        total_bs=float(v.total_bs),
        estado=v.estado,
        lineas=[
            LineaVentaResumen(
                id=l.id,
                producto=l.producto,
                cantidad=float(l.cantidad),
                unidad_medida=l.unidad_medida,
                precio_unitario_bs=float(l.precio_unitario_bs),
                subtotal_bs=float(l.subtotal_bs),
                lote_codigo=l.lote_codigo,
                unidad_origen_id=l.unidad_origen_id,
            )
            for l in v.lineas
        ],
        fecha_registro=v.fecha_registro,
    )


@router_ventas.get("/", response_model=list[VentaResumen])
def listar_ventas(
    db: DbSession,
    _: CurrentUser,
    desde: Optional[date] = None,
    hasta: Optional[date] = None,
    comprador_nombre: Optional[str] = None,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
):
    """Lista ventas con filtros. Admin/técnico ven todo."""
    from sqlalchemy.orm import selectinload
    q = db.query(Venta).options(selectinload(Venta.lineas))

    if desde:
        q = q.filter(Venta.fecha_venta >= desde)
    if hasta:
        q = q.filter(Venta.fecha_venta <= hasta)
    if comprador_nombre:
        q = q.filter(Venta.comprador_nombre.ilike(f"%{comprador_nombre}%"))

    ventas = q.order_by(desc(Venta.fecha_venta)).offset(offset).limit(limit).all()
    return [_venta_a_resumen(v) for v in ventas]


@router_ventas.get("/{venta_id}", response_model=VentaResumen)
def obtener_venta(
    venta_id: int,
    db: DbSession,
    _: CurrentUser,
):
    """Detalle de una venta (para comprobante)."""
    from sqlalchemy.orm import selectinload
    v = (
        db.query(Venta)
        .options(selectinload(Venta.lineas))
        .filter(Venta.id == venta_id)
        .first()
    )
    if not v:
        raise HTTPException(status_code=404, detail="Venta no encontrada.")
    return _venta_a_resumen(v)


@router_ventas.delete("/{venta_id}", status_code=204)
def cancelar_venta(
    venta_id: int,
    db: DbSession,
    _: TecnicoOAdmin,
):
    """
    Cancela una venta y devuelve las cantidades al inventario.
    Solo técnico/admin.
    """
    from sqlalchemy.orm import selectinload
    v = (
        db.query(Venta)
        .options(selectinload(Venta.lineas))
        .filter(Venta.id == venta_id)
        .first()
    )
    if not v:
        raise HTTPException(status_code=404, detail="Venta no encontrada.")
    if v.estado == EstadoVenta.cancelada:
        raise HTTPException(status_code=409, detail="La venta ya está cancelada.")

    # Revertir inventario
    for linea in v.lineas:
        _actualizar_inventario(
            db, linea.producto, float(linea.cantidad), unidad_medida=linea.unidad_medida
        )

    v.estado = EstadoVenta.cancelada
    db.commit()

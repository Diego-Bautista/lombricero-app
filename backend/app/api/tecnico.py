"""
M3 — Panel Técnico: monitoreo de unidades, alertas predictivas y visitas de campo.

El técnico ve:
  - Panel de urgencia: unidades ordenadas por semáforo (rojo > amarillo > verde)
  - Alertas activas + historia
  - Registro y consulta de visitas técnicas
  - Asignación de unidades/participantes

Todos los endpoints requieren rol técnico o admin.
"""
from datetime import date, datetime
from typing import Optional

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import func, desc, and_
from sqlalchemy.orm import selectinload

from app.api.deps import TecnicoOAdmin, AdminUser, DbSession
from app.models.unidad import Unidad, SemaforoActividad, EstadoUnidad
from app.models.usuario import Usuario, RolUsuario
from app.models.alerta import AlertaGenerada, ReglaAlerta, EstadoAlerta, NivelAlerta, TipoAlerta
from app.models.visita import VisitaTecnica
from app.models.reporte import ReporteChat

router = APIRouter(prefix="/tecnico", tags=["M3 — Monitoreo Técnico"])


# ── Schemas ───────────────────────────────────────────────────────────────────

class UnidadUrgenciaResumen(BaseModel):
    """Vista de una unidad en el panel de urgencia del técnico."""
    id: int
    codigo: str
    nombre_punto: str
    municipio: Optional[str]
    semaforo: SemaforoActividad
    dias_sin_reporte: int
    fecha_ultimo_reporte: Optional[datetime]
    responsable_nombre: Optional[str]
    responsable_telefono: Optional[str]
    alertas_activas: int = 0
    ultimo_olor: Optional[str] = None
    ultima_humedad: Optional[str] = None

    model_config = {"from_attributes": True}


class AlertaResumen(BaseModel):
    id: int
    tipo: TipoAlerta
    nivel: NivelAlerta
    mensaje: str
    estado: EstadoAlerta
    unidad_id: int
    unidad_codigo: str
    unidad_nombre: str
    fecha_generacion: datetime
    atendida_por_nombre: Optional[str] = None
    fecha_atencion: Optional[datetime] = None
    notas_atencion: Optional[str] = None

    model_config = {"from_attributes": True}


class AtenderAlerta(BaseModel):
    estado: EstadoAlerta = Field(
        ...,
        description="Nuevo estado: 'atendida' o 'ignorada'"
    )
    notas_atencion: Optional[str] = Field(
        None,
        description="Notas del técnico sobre la acción tomada"
    )


class VisitaCrear(BaseModel):
    unidad_id: int
    fecha_visita: date
    puntuacion_cumplimiento: Optional[int] = Field(None, ge=0, le=100)
    observaciones: Optional[str] = None
    foto_url: Optional[str] = None
    proxima_visita_fecha: Optional[date] = None


class VisitaResumen(BaseModel):
    id: int
    unidad_id: int
    unidad_codigo: str
    unidad_nombre: str
    tecnico_nombre: str
    fecha_visita: date
    puntuacion_cumplimiento: Optional[int]
    observaciones: Optional[str]
    foto_url: Optional[str]
    proxima_visita_fecha: Optional[date]
    fecha_registro: datetime

    model_config = {"from_attributes": True}


class ReglaAlertaResumen(BaseModel):
    id: int
    tipo: TipoAlerta
    nivel: NivelAlerta
    activa: bool
    parametros: dict
    descripcion: str
    notificar_tecnico: bool
    notificar_admin: bool

    model_config = {"from_attributes": True}


class ReglaAlertaActualizar(BaseModel):
    activa: Optional[bool] = None
    parametros: Optional[dict] = None
    descripcion: Optional[str] = None
    notificar_tecnico: Optional[bool] = None
    notificar_admin: Optional[bool] = None


# ── Panel de urgencia ─────────────────────────────────────────────────────────

@router.get("/panel-urgencia", response_model=list[UnidadUrgenciaResumen])
def panel_urgencia(
    db: DbSession,
    usuario: TecnicoOAdmin,
    solo_alertas: bool = Query(
        False,
        description="Si es True, devuelve solo unidades con alertas activas"
    ),
    semaforo: Optional[SemaforoActividad] = None,
    limit: int = Query(100, ge=1, le=200),
):
    """
    Panel principal del técnico: unidades ordenadas por urgencia.

    Orden: rojo primero → amarillo → verde,
    luego por cantidad de días sin reporte (descendente).

    Incluye para cada unidad:
    - Conteo de alertas activas
    - Último olor/humedad reportados (indicadores rápidos)
    """
    from sqlalchemy import case

    q = (
        db.query(Unidad)
        .options(selectinload(Unidad.responsable))
        .filter(Unidad.estado == EstadoUnidad.activa)
    )

    if semaforo:
        q = q.filter(Unidad.semaforo == semaforo)

    q = q.order_by(
        case(
            {SemaforoActividad.rojo: 0, SemaforoActividad.amarillo: 1},
            value=Unidad.semaforo,
            else_=2,
        ),
        Unidad.dias_sin_reporte.desc(),
    ).limit(limit)

    unidades = q.all()

    # Contar alertas activas por unidad (bulk query)
    unidad_ids = [u.id for u in unidades]
    alertas_por_unidad: dict[int, int] = {}
    if unidad_ids:
        conteos = (
            db.query(AlertaGenerada.unidad_id, func.count(AlertaGenerada.id).label("cnt"))
            .filter(
                AlertaGenerada.unidad_id.in_(unidad_ids),
                AlertaGenerada.estado == EstadoAlerta.activa,
            )
            .group_by(AlertaGenerada.unidad_id)
            .all()
        )
        alertas_por_unidad = {uid: cnt for uid, cnt in conteos}

    # Último reporte por unidad para indicadores rápidos
    ultimo_reporte_por_unidad: dict[int, ReporteChat] = {}
    if unidad_ids:
        subq = (
            db.query(
                ReporteChat.unidad_id,
                func.max(ReporteChat.fecha_reporte).label("max_fecha"),
            )
            .filter(ReporteChat.unidad_id.in_(unidad_ids))
            .group_by(ReporteChat.unidad_id)
            .subquery()
        )
        ultimos = (
            db.query(ReporteChat)
            .join(
                subq,
                and_(
                    ReporteChat.unidad_id == subq.c.unidad_id,
                    ReporteChat.fecha_reporte == subq.c.max_fecha,
                )
            )
            .all()
        )
        for r in ultimos:
            ultimo_reporte_por_unidad[r.unidad_id] = r

    resultado = []
    for u in unidades:
        ultimo = ultimo_reporte_por_unidad.get(u.id)
        cnt_alertas = alertas_por_unidad.get(u.id, 0)

        if solo_alertas and cnt_alertas == 0:
            continue

        resultado.append(UnidadUrgenciaResumen(
            id=u.id,
            codigo=u.codigo,
            nombre_punto=u.nombre_punto,
            municipio=u.municipio,
            semaforo=u.semaforo,
            dias_sin_reporte=u.dias_sin_reporte,
            fecha_ultimo_reporte=u.fecha_ultimo_reporte,
            responsable_nombre=u.responsable.nombre if u.responsable else None,
            responsable_telefono=u.responsable.telefono if u.responsable else None,
            alertas_activas=cnt_alertas,
            ultimo_olor=ultimo.olor.value if ultimo else None,
            ultima_humedad=ultimo.humedad.value if ultimo else None,
        ))

    return resultado


# ── Alertas ───────────────────────────────────────────────────────────────────

@router.get("/alertas", response_model=list[AlertaResumen])
def listar_alertas(
    db: DbSession,
    _: TecnicoOAdmin,
    estado: Optional[EstadoAlerta] = EstadoAlerta.activa,
    nivel: Optional[NivelAlerta] = None,
    unidad_id: Optional[int] = None,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
):
    """
    Lista alertas generadas. Por defecto muestra las activas, más recientes primero.
    """
    q = (
        db.query(AlertaGenerada)
        .options(
            selectinload(AlertaGenerada.regla),
            selectinload(AlertaGenerada.unidad),
        )
    )

    if estado:
        q = q.filter(AlertaGenerada.estado == estado)
    if nivel:
        q = q.join(ReglaAlerta).filter(ReglaAlerta.nivel == nivel)
    if unidad_id:
        q = q.filter(AlertaGenerada.unidad_id == unidad_id)

    alertas = q.order_by(desc(AlertaGenerada.fecha_generacion)).offset(offset).limit(limit).all()

    resultado = []
    for a in alertas:
        atendida_por_nombre = None
        if a.atendida_por:
            u = db.query(Usuario).filter(Usuario.id == a.atendida_por).first()
            atendida_por_nombre = u.nombre if u else None

        resultado.append(AlertaResumen(
            id=a.id,
            tipo=a.regla.tipo,
            nivel=a.regla.nivel,
            mensaje=a.mensaje,
            estado=a.estado,
            unidad_id=a.unidad_id,
            unidad_codigo=a.unidad.codigo,
            unidad_nombre=a.unidad.nombre_punto,
            fecha_generacion=a.fecha_generacion,
            atendida_por_nombre=atendida_por_nombre,
            fecha_atencion=a.fecha_atencion,
            notas_atencion=a.notas_atencion,
        ))

    return resultado


@router.patch("/alertas/{alerta_id}", response_model=AlertaResumen)
def atender_alerta(
    alerta_id: int,
    datos: AtenderAlerta,
    db: DbSession,
    usuario: TecnicoOAdmin,
):
    """
    Marca una alerta como atendida o ignorada.
    Registra el técnico que la atendió y la fecha.
    """
    if datos.estado == EstadoAlerta.activa:
        raise HTTPException(
            status_code=422,
            detail="Para atender una alerta usa estado 'atendida' o 'ignorada'."
        )

    alerta = (
        db.query(AlertaGenerada)
        .options(
            selectinload(AlertaGenerada.regla),
            selectinload(AlertaGenerada.unidad),
        )
        .filter(AlertaGenerada.id == alerta_id)
        .first()
    )
    if not alerta:
        raise HTTPException(status_code=404, detail="Alerta no encontrada.")

    if alerta.estado != EstadoAlerta.activa:
        raise HTTPException(
            status_code=409,
            detail=f"La alerta ya fue {alerta.estado.value}."
        )

    alerta.estado = datos.estado
    alerta.atendida_por = usuario.id
    alerta.fecha_atencion = datetime.now()
    alerta.notas_atencion = datos.notas_atencion
    db.commit()
    db.refresh(alerta)

    return AlertaResumen(
        id=alerta.id,
        tipo=alerta.regla.tipo,
        nivel=alerta.regla.nivel,
        mensaje=alerta.mensaje,
        estado=alerta.estado,
        unidad_id=alerta.unidad_id,
        unidad_codigo=alerta.unidad.codigo,
        unidad_nombre=alerta.unidad.nombre_punto,
        fecha_generacion=alerta.fecha_generacion,
        atendida_por_nombre=usuario.nombre,
        fecha_atencion=alerta.fecha_atencion,
        notas_atencion=alerta.notas_atencion,
    )


# ── Reglas de alerta ──────────────────────────────────────────────────────────

@router.get("/reglas-alerta", response_model=list[ReglaAlertaResumen])
def listar_reglas(
    db: DbSession,
    _: TecnicoOAdmin,
):
    """Lista todas las reglas de alerta configuradas."""
    return db.query(ReglaAlerta).order_by(ReglaAlerta.id).all()


@router.patch("/reglas-alerta/{regla_id}", response_model=ReglaAlertaResumen)
def actualizar_regla(
    regla_id: int,
    datos: ReglaAlertaActualizar,
    db: DbSession,
    _: AdminUser,
):
    """
    Actualiza parámetros de una regla de alerta (solo admin).
    Permite activar/desactivar y ajustar umbrales.
    """
    regla = db.query(ReglaAlerta).filter(ReglaAlerta.id == regla_id).first()
    if not regla:
        raise HTTPException(status_code=404, detail="Regla no encontrada.")

    for campo, valor in datos.model_dump(exclude_unset=True).items():
        setattr(regla, campo, valor)

    db.commit()
    db.refresh(regla)
    return regla


# ── Visitas técnicas ──────────────────────────────────────────────────────────

@router.get("/visitas", response_model=list[VisitaResumen])
def listar_visitas(
    db: DbSession,
    usuario: TecnicoOAdmin,
    unidad_id: Optional[int] = None,
    tecnico_id: Optional[int] = None,
    desde: Optional[date] = None,
    hasta: Optional[date] = None,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
):
    """
    Lista visitas técnicas con filtros.
    Un técnico (no admin) solo ve sus propias visitas.
    """
    q = (
        db.query(VisitaTecnica)
        .options(
            selectinload(VisitaTecnica.unidad),
            selectinload(VisitaTecnica.tecnico),
        )
    )

    # Técnico no admin → solo sus visitas
    if usuario.rol == RolUsuario.tecnico:
        q = q.filter(VisitaTecnica.tecnico_id == usuario.id)
    elif tecnico_id:
        q = q.filter(VisitaTecnica.tecnico_id == tecnico_id)

    if unidad_id:
        q = q.filter(VisitaTecnica.unidad_id == unidad_id)
    if desde:
        q = q.filter(VisitaTecnica.fecha_visita >= desde)
    if hasta:
        q = q.filter(VisitaTecnica.fecha_visita <= hasta)

    visitas = q.order_by(desc(VisitaTecnica.fecha_visita)).offset(offset).limit(limit).all()

    return [
        VisitaResumen(
            id=v.id,
            unidad_id=v.unidad_id,
            unidad_codigo=v.unidad.codigo,
            unidad_nombre=v.unidad.nombre_punto,
            tecnico_nombre=v.tecnico.nombre,
            fecha_visita=v.fecha_visita,
            puntuacion_cumplimiento=v.puntuacion_cumplimiento,
            observaciones=v.observaciones,
            foto_url=v.foto_url,
            proxima_visita_fecha=v.proxima_visita_fecha,
            fecha_registro=v.fecha_registro,
        )
        for v in visitas
    ]


@router.post("/visitas", response_model=VisitaResumen, status_code=201)
def registrar_visita(
    datos: VisitaCrear,
    db: DbSession,
    usuario: TecnicoOAdmin,
):
    """
    Registra una visita técnica de campo.
    La visita queda vinculada al técnico autenticado.
    """
    # Verificar que la unidad existe
    unidad = (
        db.query(Unidad)
        .filter(Unidad.id == datos.unidad_id)
        .first()
    )
    if not unidad:
        raise HTTPException(status_code=404, detail="Unidad no encontrada.")

    visita = VisitaTecnica(
        unidad_id=datos.unidad_id,
        tecnico_id=usuario.id,
        fecha_visita=datos.fecha_visita,
        puntuacion_cumplimiento=datos.puntuacion_cumplimiento,
        observaciones=datos.observaciones,
        foto_url=datos.foto_url,
        proxima_visita_fecha=datos.proxima_visita_fecha,
    )
    db.add(visita)
    db.commit()
    db.refresh(visita)

    return VisitaResumen(
        id=visita.id,
        unidad_id=visita.unidad_id,
        unidad_codigo=unidad.codigo,
        unidad_nombre=unidad.nombre_punto,
        tecnico_nombre=usuario.nombre,
        fecha_visita=visita.fecha_visita,
        puntuacion_cumplimiento=visita.puntuacion_cumplimiento,
        observaciones=visita.observaciones,
        foto_url=visita.foto_url,
        proxima_visita_fecha=visita.proxima_visita_fecha,
        fecha_registro=visita.fecha_registro,
    )


@router.get("/visitas/{visita_id}", response_model=VisitaResumen)
def obtener_visita(
    visita_id: int,
    db: DbSession,
    usuario: TecnicoOAdmin,
):
    """Detalle de una visita técnica."""
    v = (
        db.query(VisitaTecnica)
        .options(
            selectinload(VisitaTecnica.unidad),
            selectinload(VisitaTecnica.tecnico),
        )
        .filter(VisitaTecnica.id == visita_id)
        .first()
    )
    if not v:
        raise HTTPException(status_code=404, detail="Visita no encontrada.")

    # Técnico no admin solo ve sus propias visitas
    if usuario.rol == RolUsuario.tecnico and v.tecnico_id != usuario.id:
        raise HTTPException(status_code=403, detail="Acceso denegado.")

    return VisitaResumen(
        id=v.id,
        unidad_id=v.unidad_id,
        unidad_codigo=v.unidad.codigo,
        unidad_nombre=v.unidad.nombre_punto,
        tecnico_nombre=v.tecnico.nombre,
        fecha_visita=v.fecha_visita,
        puntuacion_cumplimiento=v.puntuacion_cumplimiento,
        observaciones=v.observaciones,
        foto_url=v.foto_url,
        proxima_visita_fecha=v.proxima_visita_fecha,
        fecha_registro=v.fecha_registro,
    )


# ── Resumen de actividad del técnico ─────────────────────────────────────────

@router.get("/mi-resumen", response_model=dict)
def mi_resumen(
    db: DbSession,
    usuario: TecnicoOAdmin,
):
    """
    Resumen personal del técnico:
    - Unidades asignadas
    - Alertas activas a atender
    - Visitas del mes actual
    - Próximas visitas programadas
    """
    from datetime import date
    hoy = date.today()
    inicio_mes = hoy.replace(day=1)

    # Unidades que tienen participantes asignados a este técnico
    from app.models.participante import Participante

    participantes_ids = [
        p.usuario_id for p in
        db.query(Participante.usuario_id)
        .filter(Participante.tecnico_asignado_id == usuario.id)
        .all()
    ]

    unidades_asignadas = (
        db.query(func.count(Unidad.id))
        .filter(
            Unidad.responsable_id.in_(participantes_ids),
            Unidad.estado == EstadoUnidad.activa,
        )
        .scalar() or 0
    )

    alertas_activas = (
        db.query(func.count(AlertaGenerada.id))
        .join(Unidad, AlertaGenerada.unidad_id == Unidad.id)
        .filter(
            AlertaGenerada.estado == EstadoAlerta.activa,
            Unidad.responsable_id.in_(participantes_ids),
        )
        .scalar() or 0
    )

    visitas_mes = (
        db.query(func.count(VisitaTecnica.id))
        .filter(
            VisitaTecnica.tecnico_id == usuario.id,
            VisitaTecnica.fecha_visita >= inicio_mes,
        )
        .scalar() or 0
    )

    proximas_visitas = (
        db.query(VisitaTecnica)
        .options(selectinload(VisitaTecnica.unidad))
        .filter(
            VisitaTecnica.tecnico_id == usuario.id,
            VisitaTecnica.proxima_visita_fecha >= hoy,
        )
        .order_by(VisitaTecnica.proxima_visita_fecha)
        .limit(5)
        .all()
    )

    return {
        "tecnico": usuario.nombre,
        "unidades_asignadas": unidades_asignadas,
        "alertas_activas_en_mis_unidades": alertas_activas,
        "visitas_realizadas_este_mes": visitas_mes,
        "proximas_visitas": [
            {
                "unidad_codigo": v.unidad.codigo,
                "unidad_nombre": v.unidad.nombre_punto,
                "fecha": v.proxima_visita_fecha.isoformat(),
            }
            for v in proximas_visitas
        ],
    }

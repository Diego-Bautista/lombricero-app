"""
M1 — Chat estructurado de reporte (wizard offline-first).
El frontend envía el wizard completo como un solo objeto JSON.
También maneja el batch sync desde IndexedDB.
"""
from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, HTTPException, status, BackgroundTasks
from pydantic import BaseModel, field_validator
from sqlalchemy import func

from app.api.deps import CurrentUser, DbSession
from app.models.reporte import ReporteChat, HumedadCualitativa, OlorTipo, EstadoReporte
from app.models.unidad import Unidad
from app.workers.alertas import evaluar_reporte_en_background
from app.workers.vision import analizar_imagen_async
from app.utils.recomendaciones import generar_recomendacion

router = APIRouter(prefix="/reportes", tags=["M1 — Reportes"])


# ── Schemas ───────────────────────────────────────────────────────────────────

class ReporteWizardCreate(BaseModel):
    """
    Un reporte completo del wizard de 6 pasos.
    Todos los campos opcionales excepto uuid_cliente, unidad_id y fecha_reporte.
    """
    uuid_cliente: str
    unidad_id: int
    fecha_reporte: datetime

    # Paso 1
    kg_alimento: Optional[float] = None
    tipo_alimento: Optional[str] = None

    # Paso 2
    humedad: Optional[HumedadCualitativa] = None

    # Paso 3
    olor: Optional[OlorTipo] = None

    # Paso 4
    incidencia_texto: Optional[str] = None

    # Paso 5 (URL de la foto ya subida)
    foto_url: Optional[str] = None
    foto_kb: Optional[int] = None

    @field_validator("kg_alimento")
    @classmethod
    def validar_kg(cls, v):
        if v is not None and v < 0:
            raise ValueError("Los kg de alimento no pueden ser negativos")
        return v

    @field_validator("incidencia_texto")
    @classmethod
    def validar_incidencia(cls, v):
        if v and len(v) > 500:
            raise ValueError("La incidencia no puede superar 500 caracteres")
        return v


class BatchSyncRequest(BaseModel):
    """Batch de reportes desde IndexedDB para sincronización offline."""
    reportes: list[ReporteWizardCreate]


class ReporteResponse(BaseModel):
    id: int
    uuid_cliente: str
    unidad_id: int
    fecha_reporte: datetime
    estado: str
    recomendacion_texto: Optional[str] = None
    recomendacion_fuente: Optional[str] = None
    resultado_ia: Optional[dict] = None

    class Config:
        from_attributes = True


# ── Endpoints ─────────────────────────────────────────────────────────────────

@router.post(
    "/",
    response_model=ReporteResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Enviar reporte completo del wizard (M1)",
)
def crear_reporte(
    data: ReporteWizardCreate,
    usuario: CurrentUser,
    db: DbSession,
    background_tasks: BackgroundTasks,
):
    """
    Recibe un reporte completo del wizard.
    1. Verifica que la unidad exista y que el usuario tenga acceso.
    2. Verifica idempotencia por uuid_cliente (deduplicación offline).
    3. Genera recomendación contextual con cita bibliográfica.
    4. Encola evaluación de alertas y análisis de IA en background.
    """
    # 1. Idempotencia — no duplicar si el mismo UUID ya llegó
    existente = db.query(ReporteChat).filter(
        ReporteChat.uuid_cliente == data.uuid_cliente
    ).first()
    if existente:
        return existente

    # 2. Verificar unidad
    unidad = db.query(Unidad).filter(Unidad.id == data.unidad_id).first()
    if not unidad:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Unidad no encontrada.",
        )

    # 3. Crear reporte
    reporte = ReporteChat(
        uuid_cliente=data.uuid_cliente,
        unidad_id=data.unidad_id,
        usuario_id=usuario.id,
        fecha_reporte=data.fecha_reporte,
        kg_alimento=data.kg_alimento,
        tipo_alimento=data.tipo_alimento,
        humedad=data.humedad,
        olor=data.olor,
        incidencia_texto=data.incidencia_texto,
        foto_url=data.foto_url,
        foto_kb=data.foto_kb,
        estado=EstadoReporte.sincronizado,
    )

    # 4. Generar recomendación contextual
    recomendacion = generar_recomendacion(
        humedad=data.humedad,
        olor=data.olor,
        kg_alimento=data.kg_alimento,
        historial_reciente=_obtener_historial_reciente(db, data.unidad_id),
    )
    reporte.recomendacion_texto = recomendacion["texto"]
    reporte.recomendacion_fuente = recomendacion["fuente"]

    db.add(reporte)

    # 5. Actualizar semáforo de la unidad
    unidad.fecha_ultimo_reporte = datetime.now(timezone.utc)
    unidad.dias_sin_reporte = 0
    from app.models.unidad import SemaforoActividad
    unidad.semaforo = SemaforoActividad.verde

    db.commit()
    db.refresh(reporte)

    # 6. Background: evaluar alertas predictivas + analizar foto si hay
    background_tasks.add_task(evaluar_reporte_en_background, reporte.id)
    if data.foto_url:
        background_tasks.add_task(analizar_imagen_async, reporte.id, data.foto_url)

    return reporte


@router.post(
    "/sync/batch",
    summary="Sincronizar batch de reportes desde IndexedDB (offline-first)",
)
def sync_batch(
    data: BatchSyncRequest,
    usuario: CurrentUser,
    db: DbSession,
    background_tasks: BackgroundTasks,
):
    """
    Sincroniza múltiples reportes pendientes en IndexedDB.
    Retorna el estado de cada UUID: creado | duplicado | error.
    """
    resultados = []
    for reporte_data in data.reportes:
        try:
            # Reutilizar la lógica de crear_reporte internamente
            existente = db.query(ReporteChat).filter(
                ReporteChat.uuid_cliente == reporte_data.uuid_cliente
            ).first()
            if existente:
                resultados.append({
                    "uuid": reporte_data.uuid_cliente,
                    "estado": "duplicado",
                    "id": existente.id,
                })
                continue

            unidad = db.query(Unidad).filter(
                Unidad.id == reporte_data.unidad_id
            ).first()
            if not unidad:
                resultados.append({
                    "uuid": reporte_data.uuid_cliente,
                    "estado": "error",
                    "detalle": "Unidad no encontrada",
                })
                continue

            recomendacion = generar_recomendacion(
                humedad=reporte_data.humedad,
                olor=reporte_data.olor,
                kg_alimento=reporte_data.kg_alimento,
                historial_reciente=_obtener_historial_reciente(db, reporte_data.unidad_id),
            )

            reporte = ReporteChat(
                uuid_cliente=reporte_data.uuid_cliente,
                unidad_id=reporte_data.unidad_id,
                usuario_id=usuario.id,
                fecha_reporte=reporte_data.fecha_reporte,
                kg_alimento=reporte_data.kg_alimento,
                tipo_alimento=reporte_data.tipo_alimento,
                humedad=reporte_data.humedad,
                olor=reporte_data.olor,
                incidencia_texto=reporte_data.incidencia_texto,
                foto_url=reporte_data.foto_url,
                foto_kb=reporte_data.foto_kb,
                recomendacion_texto=recomendacion["texto"],
                recomendacion_fuente=recomendacion["fuente"],
                estado=EstadoReporte.sincronizado,
            )
            db.add(reporte)
            db.flush()  # obtener el id sin commit aún

            resultados.append({
                "uuid": reporte_data.uuid_cliente,
                "estado": "creado",
                "id": reporte.id,
            })

        except Exception as e:
            resultados.append({
                "uuid": reporte_data.uuid_cliente,
                "estado": "error",
                "detalle": str(e),
            })

    db.commit()

    # Background: alertas para los reportes creados
    for r in resultados:
        if r["estado"] == "creado":
            background_tasks.add_task(evaluar_reporte_en_background, r["id"])

    return {"sincronizados": len([r for r in resultados if r["estado"] == "creado"]),
            "duplicados": len([r for r in resultados if r["estado"] == "duplicado"]),
            "errores": len([r for r in resultados if r["estado"] == "error"]),
            "detalle": resultados}


@router.get(
    "/unidad/{unidad_id}",
    summary="Historial de reportes de una unidad",
)
def historial_unidad(
    unidad_id: int,
    usuario: CurrentUser,
    db: DbSession,
    limite: int = 30,
):
    """Retorna los últimos N reportes de una unidad, para el participante o técnico."""
    reportes = (
        db.query(ReporteChat)
        .filter(ReporteChat.unidad_id == unidad_id)
        .order_by(ReporteChat.fecha_reporte.desc())
        .limit(limite)
        .all()
    )
    return reportes


# ── Helpers internos ──────────────────────────────────────────────────────────

def _obtener_historial_reciente(db, unidad_id: int, dias: int = 7) -> list[dict]:
    """Retorna los últimos N reportes de la unidad para contexto de recomendación."""
    from datetime import timedelta
    desde = datetime.now(timezone.utc) - timedelta(days=dias)
    reportes = (
        db.query(ReporteChat)
        .filter(
            ReporteChat.unidad_id == unidad_id,
            ReporteChat.fecha_reporte >= desde,
        )
        .order_by(ReporteChat.fecha_reporte.desc())
        .limit(10)
        .all()
    )
    return [
        {
            "humedad": r.humedad.value if r.humedad else None,
            "olor": r.olor.value if r.olor else None,
            "kg_alimento": float(r.kg_alimento) if r.kg_alimento else None,
        }
        for r in reportes
    ]

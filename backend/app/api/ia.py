"""
M6 — Reconocimiento visual de lombrices (Claude Vision API).

Flujo:
  1. Cliente comprime imagen a ≤500 KB (en el frontend, antes de subir)
  2. POST /ia/analizar → sube la imagen, encola tarea Celery
  3. La tarea llama a Claude 3.5 Sonnet Vision y guarda ResultadoIA
  4. GET /ia/resultado/{resultado_id} → obtiene el resultado cuando esté listo

Nota sobre V1: no existe modelo pre-entrenado offline para lombrices.
La clasificación usa Claude Vision API con prompt especializado que cita:
  - Malewski et al. (2025) Applied Sciences 15, 6597 — ID de especie
  - Edwards & Arancon (2022) Biology and Ecology of Earthworms — estado de salud

Ver: app/workers/vision.py para el prompt y la lógica de análisis.
"""
import os
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional

from fastapi import (
    APIRouter, HTTPException, UploadFile, File, Form,
    BackgroundTasks, status
)
from pydantic import BaseModel

from app.api.deps import CurrentUser, DbSession
from app.models.reporte import ResultadoIA, EstadoSaludIA
from app.models.unidad import Unidad
from app.models.usuario import RolUsuario
from app.core.config import settings

router = APIRouter(prefix="/ia", tags=["M6 — Análisis Visual IA"])

# Tamaño máximo: 500 KB (el frontend debe comprimir antes de enviar)
MAX_IMAGEN_KB = 500
FORMATOS_PERMITIDOS = {"image/jpeg", "image/png", "image/webp"}

# Directorio de almacenamiento de imágenes
UPLOAD_DIR = Path("uploads/fotos")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


# ── Schemas ───────────────────────────────────────────────────────────────────

class ResultadoIAResumen(BaseModel):
    id: int
    estado_salud: EstadoSaludIA
    especie_detectada: Optional[str]
    confianza_pct: Optional[int]
    hallazgos_tecnicos: Optional[dict]
    mensaje_participante: Optional[str]
    accion_recomendada: Optional[str]
    fuente_bibliografica: Optional[str]
    requiere_alerta: bool
    modelo_usado: Optional[str]
    foto_url: str
    procesado: bool
    fecha_analisis: datetime

    model_config = {"from_attributes": True}


class AnalisisEncolado(BaseModel):
    mensaje: str
    resultado_ia_id: int
    foto_url: str
    estado: str = "procesando"


# ── Endpoints ─────────────────────────────────────────────────────────────────

@router.post("/analizar", response_model=AnalisisEncolado, status_code=202)
async def analizar_imagen(
    background_tasks: BackgroundTasks,
    db: DbSession,
    usuario: CurrentUser,
    foto: UploadFile = File(..., description="Foto JPG/PNG/WebP ≤500 KB"),
    unidad_id: int = Form(...),
    reporte_id: Optional[int] = Form(
        None,
        description="ID del reporte al que pertenece esta foto (opcional)"
    ),
):
    """
    Sube una foto de la unidad y encola el análisis con Claude Vision.

    **Importante**: El cliente DEBE comprimir la imagen a ≤500 KB antes de enviar.
    Imágenes más grandes serán rechazadas.

    El análisis es asíncrono. Usa GET /ia/resultado/{resultado_ia_id}
    para obtener el resultado cuando esté listo.

    Fuentes:
    - Malewski et al. (2025) Applied Sciences 15, 6597 — clasificación de especie
    - Edwards & Arancon (2022) Biology and Ecology of Earthworms — estado de salud
    """
    # Validar tipo de archivo
    if foto.content_type not in FORMATOS_PERMITIDOS:
        raise HTTPException(
            status_code=422,
            detail=f"Formato no soportado: {foto.content_type}. "
                   f"Usa JPG, PNG o WebP."
        )

    # Leer y validar tamaño
    contenido = await foto.read()
    kb = len(contenido) / 1024

    if kb > MAX_IMAGEN_KB:
        raise HTTPException(
            status_code=413,
            detail=(
                f"Imagen demasiado grande: {kb:.0f} KB. "
                f"Máximo permitido: {MAX_IMAGEN_KB} KB. "
                f"Comprime la imagen antes de enviar."
            )
        )

    # Verificar acceso a la unidad
    unidad = db.query(Unidad).filter(Unidad.id == unidad_id).first()
    if not unidad:
        raise HTTPException(status_code=404, detail="Unidad no encontrada.")
    if usuario.rol == RolUsuario.productor and unidad.responsable_id != usuario.id:
        raise HTTPException(status_code=403, detail="No tienes acceso a esta unidad.")

    # Guardar imagen en disco (en producción usar S3/MinIO)
    ext = Path(foto.filename or "foto.jpg").suffix.lower() or ".jpg"
    nombre_archivo = f"{uuid.uuid4().hex}{ext}"
    ruta_relativa = f"uploads/fotos/{nombre_archivo}"
    ruta_absoluta = UPLOAD_DIR / nombre_archivo

    with open(ruta_absoluta, "wb") as f:
        f.write(contenido)

    # Crear registro ResultadoIA pendiente
    resultado = ResultadoIA(
        foto_url=ruta_relativa,  # se actualiza con la URL final al procesar
        estado_salud=EstadoSaludIA.no_determinado,
        mensaje_participante="Análisis en progreso...",
        requiere_alerta=False,
        modelo_usado="claude-3-5-sonnet-20241022",
    )
    db.add(resultado)
    db.flush()  # obtener resultado.id

    # Guardar foto_url en el objeto reporte si se proporcionó
    if reporte_id:
        from app.models.reporte import ReporteChat
        reporte = db.query(ReporteChat).filter(ReporteChat.id == reporte_id).first()
        if reporte:
            reporte.foto_url = ruta_relativa
            reporte.foto_kb = int(kb)
            reporte.resultado_ia_id = resultado.id

    db.commit()

    # Encolar análisis asíncrono con Celery
    from app.workers.vision import analizar_imagen_async
    analizar_imagen_async.apply_async(
        kwargs={
            "resultado_ia_id": resultado.id,
            "foto_path": str(ruta_absoluta),
            "unidad_id": unidad_id,
            "reporte_id": reporte_id,
        },
        countdown=1,  # iniciar en 1 segundo
    )

    return AnalisisEncolado(
        mensaje=(
            "Foto recibida. El análisis con Claude Vision comenzará en breve. "
            "Consulta el resultado en unos segundos."
        ),
        resultado_ia_id=resultado.id,
        foto_url=ruta_relativa,
    )


@router.get("/resultado/{resultado_id}", response_model=ResultadoIAResumen)
def obtener_resultado(
    resultado_id: int,
    db: DbSession,
    usuario: CurrentUser,
):
    """
    Obtiene el resultado del análisis visual.

    Estados posibles:
    - **no_determinado**: análisis pendiente o fallo en procesamiento
    - **saludable**: lombrices en buen estado
    - **atencion**: requiere monitoreo o ajuste de condiciones
    - **critico**: requiere intervención urgente del técnico
    """
    resultado = db.query(ResultadoIA).filter(ResultadoIA.id == resultado_id).first()
    if not resultado:
        raise HTTPException(status_code=404, detail="Resultado no encontrado.")

    procesado = resultado.estado_salud != EstadoSaludIA.no_determinado

    return ResultadoIAResumen(
        id=resultado.id,
        estado_salud=resultado.estado_salud,
        especie_detectada=resultado.especie_detectada,
        confianza_pct=resultado.confianza_pct,
        hallazgos_tecnicos=resultado.hallazgos_tecnicos,
        mensaje_participante=resultado.mensaje_participante,
        accion_recomendada=resultado.accion_recomendada,
        fuente_bibliografica=resultado.fuente_bibliografica,
        requiere_alerta=resultado.requiere_alerta,
        modelo_usado=resultado.modelo_usado,
        foto_url=resultado.foto_url,
        procesado=procesado,
        fecha_analisis=resultado.fecha_analisis,
    )


@router.get("/resultados/unidad/{unidad_id}", response_model=list[ResultadoIAResumen])
def resultados_por_unidad(
    unidad_id: int,
    db: DbSession,
    usuario: CurrentUser,
    limit: int = 10,
):
    """
    Últimos N análisis visuales de una unidad.
    Útil para ver el historial de salud de la unidad.
    """
    from sqlalchemy import desc
    from app.models.reporte import ReporteChat

    unidad = db.query(Unidad).filter(Unidad.id == unidad_id).first()
    if not unidad:
        raise HTTPException(status_code=404, detail="Unidad no encontrada.")
    if usuario.rol == RolUsuario.productor and unidad.responsable_id != usuario.id:
        raise HTTPException(status_code=403, detail="Acceso denegado.")

    # Buscar ResultadoIA a través de reportes de esta unidad
    reportes_con_ia = (
        db.query(ReporteChat)
        .filter(
            ReporteChat.unidad_id == unidad_id,
            ReporteChat.resultado_ia_id != None,  # noqa: E711
        )
        .order_by(desc(ReporteChat.fecha_reporte))
        .limit(limit)
        .all()
    )

    resultado_ids = [r.resultado_ia_id for r in reportes_con_ia]
    resultados = (
        db.query(ResultadoIA)
        .filter(ResultadoIA.id.in_(resultado_ids))
        .all()
    )
    resultados_map = {r.id: r for r in resultados}

    respuesta = []
    for reporte in reportes_con_ia:
        r = resultados_map.get(reporte.resultado_ia_id)
        if not r:
            continue
        respuesta.append(ResultadoIAResumen(
            id=r.id,
            estado_salud=r.estado_salud,
            especie_detectada=r.especie_detectada,
            confianza_pct=r.confianza_pct,
            hallazgos_tecnicos=r.hallazgos_tecnicos,
            mensaje_participante=r.mensaje_participante,
            accion_recomendada=r.accion_recomendada,
            fuente_bibliografica=r.fuente_bibliografica,
            requiere_alerta=r.requiere_alerta,
            modelo_usado=r.modelo_usado,
            foto_url=r.foto_url,
            procesado=r.estado_salud != EstadoSaludIA.no_determinado,
            fecha_analisis=r.fecha_analisis,
        ))

    return respuesta

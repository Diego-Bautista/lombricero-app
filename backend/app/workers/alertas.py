"""
Worker de alertas predictivas.
Celery Beat ejecuta verificar_actividad_unidades cada hora.
"""
from datetime import datetime, timezone, timedelta
from app.core.celery_app import celery_app


@celery_app.task
def verificar_actividad_unidades():
    """
    Tarea periódica (cada hora): actualiza el semáforo de actividad de todas
    las unidades activas y genera alertas para las que superan el umbral.
    """
    from app.core.database import SessionLocal
    from app.core.config import settings
    from app.models.unidad import Unidad, EstadoUnidad, SemaforoActividad
    from app.models.alerta import AlertaGenerada, NivelAlerta, EstadoAlerta, TipoAlerta

    db = SessionLocal()
    try:
        ahora = datetime.now(timezone.utc)
        unidades = db.query(Unidad).filter(
            Unidad.estado == EstadoUnidad.activa
        ).all()

        for unidad in unidades:
            # Calcular días sin reporte
            if unidad.fecha_ultimo_reporte:
                diff = ahora - unidad.fecha_ultimo_reporte.replace(tzinfo=timezone.utc)
                dias_sin_reporte = diff.days
            else:
                dias_sin_reporte = 9999  # nunca ha reportado

            unidad.dias_sin_reporte = dias_sin_reporte

            # Actualizar semáforo
            if dias_sin_reporte <= settings.ALERTA_DIAS_AMARILLO:
                unidad.semaforo = SemaforoActividad.verde
            elif dias_sin_reporte <= settings.ALERTA_DIAS_ROJO:
                unidad.semaforo = SemaforoActividad.amarillo
            else:
                unidad.semaforo = SemaforoActividad.rojo

            # Generar alerta si supera umbral de notificación
            if dias_sin_reporte == settings.ALERTA_DIAS_NOTIFICACION:
                # Verificar que no haya alerta activa reciente para esta unidad
                alerta_existente = db.query(AlertaGenerada).filter(
                    AlertaGenerada.unidad_id == unidad.id,
                    AlertaGenerada.estado == EstadoAlerta.activa,
                    AlertaGenerada.fecha_generacion >= ahora - timedelta(hours=24),
                ).first()

                if not alerta_existente:
                    alerta = AlertaGenerada(
                        regla_id=1,  # regla_sin_reporte_notificacion
                        unidad_id=unidad.id,
                        contexto={
                            "dias_sin_reporte": dias_sin_reporte,
                            "ultimo_reporte": (
                                unidad.fecha_ultimo_reporte.isoformat()
                                if unidad.fecha_ultimo_reporte else None
                            ),
                        },
                        mensaje=(
                            f"La unidad {unidad.codigo} ({unidad.nombre_punto}) "
                            f"lleva {dias_sin_reporte} días sin reportes. "
                            "Se recomienda contactar al participante responsable."
                        ),
                        estado=EstadoAlerta.activa,
                    )
                    db.add(alerta)

        db.commit()

    except Exception as e:
        db.rollback()
        raise e
    finally:
        db.close()


@celery_app.task
def evaluar_reporte_en_background(reporte_id: int):
    """
    Evalúa un reporte recién llegado para disparar alertas predictivas.
    Verifica patrones: humedad seca consecutiva, olor crítico, etc.
    """
    from app.core.database import SessionLocal
    from app.models.reporte import ReporteChat, HumedadCualitativa, OlorTipo
    from app.models.alerta import AlertaGenerada, EstadoAlerta

    db = SessionLocal()
    try:
        reporte = db.query(ReporteChat).filter(ReporteChat.id == reporte_id).first()
        if not reporte:
            return

        # Patrón: humedad seca 2+ días consecutivos
        if reporte.humedad == HumedadCualitativa.seca:
            desde = datetime.now(timezone.utc) - timedelta(days=3)
            reportes_recientes = (
                db.query(ReporteChat)
                .filter(
                    ReporteChat.unidad_id == reporte.unidad_id,
                    ReporteChat.fecha_reporte >= desde,
                    ReporteChat.id != reporte.id,
                )
                .order_by(ReporteChat.fecha_reporte.desc())
                .limit(3)
                .all()
            )
            secos_consecutivos = sum(
                1 for r in reportes_recientes
                if r.humedad == HumedadCualitativa.seca
            )
            if secos_consecutivos >= 1:
                alerta = AlertaGenerada(
                    regla_id=2,  # regla_humedad_seca_consecutiva
                    unidad_id=reporte.unidad_id,
                    contexto={"dias_secos_consecutivos": secos_consecutivos + 1},
                    mensaje=(
                        f"La unidad {reporte.unidad_id} lleva "
                        f"{secos_consecutivos + 1} días con humedad seca. "
                        "Acción recomendada: riego inmediato."
                    ),
                    estado=EstadoAlerta.activa,
                )
                db.add(alerta)

        # Patrón: olor a putrefacción — alerta inmediata
        if reporte.olor == OlorTipo.putrefaccion:
            alerta = AlertaGenerada(
                regla_id=3,  # regla_olor_critico
                unidad_id=reporte.unidad_id,
                contexto={"olor": "putrefaccion", "reporte_id": reporte_id},
                mensaje=(
                    f"La unidad {reporte.unidad_id} reportó olor a putrefacción. "
                    "Se requiere intervención técnica urgente."
                ),
                estado=EstadoAlerta.activa,
            )
            db.add(alerta)

        db.commit()

    except Exception:
        db.rollback()
    finally:
        db.close()


@celery_app.task
def disparar_alerta_ia_critica(unidad_id: int, reporte_id: int):
    """Genera una alerta cuando el análisis de IA detecta estado crítico."""
    from app.core.database import SessionLocal
    from app.models.alerta import AlertaGenerada, EstadoAlerta

    db = SessionLocal()
    try:
        alerta = AlertaGenerada(
            regla_id=4,  # regla_ia_estado_critico
            unidad_id=unidad_id,
            contexto={"reporte_id": reporte_id, "fuente": "ia_vision"},
            mensaje=(
                f"El análisis de imagen de la unidad {unidad_id} "
                "detectó un estado CRÍTICO. Visita urgente recomendada."
            ),
            estado=EstadoAlerta.activa,
        )
        db.add(alerta)
        db.commit()
    except Exception:
        db.rollback()
    finally:
        db.close()

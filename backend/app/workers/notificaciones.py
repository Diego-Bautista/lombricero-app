"""
Worker de notificaciones.
V1: notificaciones in-app (almacenadas en DB, el frontend las lee al conectarse).
V2 extensible: WhatsApp Business API, push notifications vía FCM.
"""
from app.core.celery_app import celery_app


@celery_app.task
def notificar_tecnico_alerta(alerta_id: int):
    """
    Notifica al técnico responsable de una unidad cuando se genera una alerta.
    V1: guarda la notificación en DB para que aparezca al abrir la app.
    """
    from app.core.database import SessionLocal
    from app.models.alerta import AlertaGenerada
    from app.models.unidad import Unidad

    db = SessionLocal()
    try:
        alerta = db.query(AlertaGenerada).filter(AlertaGenerada.id == alerta_id).first()
        if not alerta:
            return

        # En V1 simplemente logueamos — el técnico ve las alertas activas al abrir la app
        unidad = db.query(Unidad).filter(Unidad.id == alerta.unidad_id).first()
        unidad_nombre = unidad.nombre_punto if unidad else f"Unidad {alerta.unidad_id}"

        # TODO V2: enviar notificación push / WhatsApp
        # Para habilitar push: instalar webpush, registrar subscription del técnico
        # Para habilitar WhatsApp: integrar Twilio o Meta Business API

        print(f"[NOTIFICACIÓN] Técnico: alerta {alerta_id} para {unidad_nombre}")

    except Exception as e:
        print(f"Error en notificación: {e}")
    finally:
        db.close()

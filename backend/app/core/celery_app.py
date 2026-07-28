"""
Configuración de Celery para tareas asíncronas:
- Alertas predictivas (humedad, días sin reporte)
- Notificaciones automáticas al técnico
- Cálculo de métricas de CO₂ y dashboard
- Procesamiento de imágenes en cola
"""
from celery import Celery
from app.core.config import settings

celery_app = Celery(
    "lombricero",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=[
        "app.workers.alertas",
        "app.workers.notificaciones",
        "app.workers.metricas",
        "app.workers.vision",
    ],
)

celery_app.conf.update(
    # Serialización
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="America/Caracas",
    enable_utc=True,

    # Reintentos automáticos para conectividad venezolana degradada
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    task_max_retries=5,
    task_default_retry_delay=60,  # 1 minuto entre reintentos

    # Tareas periódicas
    beat_schedule={
        # Verificar unidades sin reporte cada hora
        "verificar-actividad-unidades": {
            "task": "app.workers.alertas.verificar_actividad_unidades",
            "schedule": 3600.0,
        },
        # Actualizar rankings de gamificación cada hora
        "actualizar-rankings": {
            "task": "app.workers.metricas.actualizar_rankings_gamificacion",
            "schedule": 3600.0,
        },
        # Calcular métricas de dashboard de impacto cada 6 horas
        "calcular-metricas-impacto": {
            "task": "app.workers.metricas.calcular_metricas_impacto",
            "schedule": 21600.0,
        },
    },
)

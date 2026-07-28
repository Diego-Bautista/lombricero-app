"""
Worker de análisis visual (M6) via Claude Vision API.
Basado en:
  - Malewski et al. (2025) para identificación de especie Eisenia fetida
  - Edwards & Arancon (2022) para evaluación de salud visual
  - The Worm Farmer's Handbook (2018) para signos de estrés
"""
import base64
import httpx
from typing import Optional

from app.core.celery_app import celery_app
from app.core.config import settings


# Prompt especializado para el análisis de lombrices
# REGLA: todo output incluye cita bibliográfica de Literatura/
PROMPT_SISTEMA_LOMBRICERO = """
Eres un sistema experto en lombricultura para el proyecto Lombricero en Venezuela.
Analiza la imagen de la unidad de lombricultura y proporciona:

1. ESTADO DE SALUD: saludable | atencion | critico | no_determinado
2. ESPECIE VISIBLE: Si se ven lombrices, indica si parecen Eisenia fetida
   (característica: cuerpo con bandas rojizas alternadas, clitelo notorio en adultos)
3. HALLAZGOS TÉCNICOS: observaciones detalladas para el técnico
4. MENSAJE SIMPLE: en lenguaje para un participante comunitario sin formación técnica
5. ACCIÓN RECOMENDADA: qué hacer ahora, en términos simples
6. FUENTE BIBLIOGRÁFICA: la referencia de Literatura/ que respalda tu evaluación

Criterios de evaluación basados en literatura científica:
- Lombrices SALUDABLES (Edwards & Arancon, 2022): color rojizo intenso, cuerpo turgente,
  movimiento activo, clitelo visible en adultos, sin lesiones visibles
- Señal de ATENCIÓN: color pálido o amarillento, menor actividad,
  sustrato muy seco o muy húmedo visible
- Estado CRÍTICO: lombrices inmóviles, coloración gris/negra, fuga masiva de lombrices,
  sustrato con olor visible a putrefacción (color negro/anaerobio)
- NO DETERMINADO: imagen borrosa, sin lombrices visibles, o ángulo inadecuado

Responde ÚNICAMENTE en JSON con esta estructura exacta:
{
  "estado_salud": "saludable|atencion|critico|no_determinado",
  "especie_detectada": "Eisenia fetida|No visible|No determinado",
  "confianza_pct": 0-100,
  "hallazgos_tecnicos": {
    "descripcion_sustrato": "...",
    "condicion_visible": "...",
    "lombrices_visibles": true|false,
    "signos_de_estres": "..."
  },
  "mensaje_participante": "Texto simple para el participante, máx 100 caracteres",
  "accion_recomendada": "Qué hacer ahora, en lenguaje simple",
  "fuente_bibliografica": "Autor (año) Título, Sección/Cap. — razón específica"
}
"""


@celery_app.task(bind=True, max_retries=3, default_retry_delay=30)
def analizar_imagen_async(self, reporte_id: int, foto_url: str):
    """
    Tarea Celery: analiza una imagen de la unidad vía Claude Vision API.
    Se ejecuta en background después de recibir el reporte.
    Si estado=critico, dispara alerta automática al técnico.
    """
    from app.core.database import SessionLocal
    from app.models.reporte import ReporteChat, ResultadoIA, EstadoSaludIA, EstadoReporte
    from app.workers.alertas import disparar_alerta_ia_critica

    db = SessionLocal()
    try:
        reporte = db.query(ReporteChat).filter(ReporteChat.id == reporte_id).first()
        if not reporte:
            return

        reporte.estado = EstadoReporte.procesando_ia
        db.commit()

        resultado_dict = _llamar_vision_api(foto_url)

        resultado = ResultadoIA(
            foto_url=foto_url,
            estado_salud=EstadoSaludIA(resultado_dict.get("estado_salud", "no_determinado")),
            especie_detectada=resultado_dict.get("especie_detectada"),
            confianza_pct=resultado_dict.get("confianza_pct"),
            hallazgos_tecnicos=resultado_dict.get("hallazgos_tecnicos"),
            mensaje_participante=resultado_dict.get("mensaje_participante", "Análisis completado."),
            accion_recomendada=resultado_dict.get("accion_recomendada"),
            fuente_bibliografica=resultado_dict.get("fuente_bibliografica"),
            requiere_alerta=(
                resultado_dict.get("estado_salud") == "critico"
            ),
            modelo_usado="claude-3-5-sonnet-20241022",
        )
        db.add(resultado)
        db.flush()

        reporte.resultado_ia_id = resultado.id
        reporte.estado = EstadoReporte.completado
        db.commit()

        # Alerta automática si estado crítico
        if resultado.requiere_alerta:
            disparar_alerta_ia_critica.delay(reporte.unidad_id, reporte_id)

    except Exception as exc:
        db.rollback()
        if reporte:
            reporte.estado = EstadoReporte.sincronizado
            db.commit()
        raise self.retry(exc=exc)
    finally:
        db.close()


def _llamar_vision_api(foto_url: str) -> dict:
    """
    Llama a Claude Vision API para analizar la imagen.
    Soporta URLs directas o base64.
    """
    import anthropic
    import json

    client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)

    # Descargar imagen si es URL
    if foto_url.startswith("http"):
        with httpx.Client(timeout=30) as http:
            response = http.get(foto_url)
            response.raise_for_status()
            image_data = base64.standard_b64encode(response.content).decode("utf-8")
            media_type = response.headers.get("content-type", "image/jpeg")
    else:
        # Asumir que ya es base64
        image_data = foto_url
        media_type = "image/jpeg"

    message = client.messages.create(
        model="claude-3-5-sonnet-20241022",
        max_tokens=1024,
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "image",
                        "source": {
                            "type": "base64",
                            "media_type": media_type,
                            "data": image_data,
                        },
                    },
                    {
                        "type": "text",
                        "text": PROMPT_SISTEMA_LOMBRICERO + "\n\nAnaliza esta imagen de la unidad de lombricultura.",
                    },
                ],
            }
        ],
    )

    response_text = message.content[0].text

    # Extraer JSON de la respuesta
    try:
        # Buscar JSON en la respuesta (puede venir con texto adicional)
        start = response_text.find("{")
        end = response_text.rfind("}") + 1
        if start >= 0 and end > start:
            return json.loads(response_text[start:end])
    except json.JSONDecodeError:
        pass

    # Fallback si no se puede parsear
    return {
        "estado_salud": "no_determinado",
        "especie_detectada": "No determinado",
        "confianza_pct": 0,
        "hallazgos_tecnicos": {"error": "No se pudo analizar la imagen"},
        "mensaje_participante": "No pudimos analizar la foto. Un técnico la revisará.",
        "accion_recomendada": "Continúa con tu monitoreo habitual.",
        "fuente_bibliografica": "N/A — análisis no disponible",
    }

"""
Motor de recomendaciones contextuales con citas bibliográficas.
REGLA INQUEBRANTABLE: toda recomendación DEBE estar respaldada por la
literatura en Literatura/. Nunca improvisar consejos técnicos.

Fuentes disponibles:
  - Edwards, C.A., Arancon, N.Q., Sherman, R. (2010). Vermiculture Technology.
    Taylor & Francis. → [VT-2010]
  - Edwards, C.A. & Arancon, N.Q. (2022). Biology and Ecology of Earthworms.
    4th ed. Springer. → [BEE-2022]
  - The Worm Farmer's Handbook (2018). Chelsea Green Publishing. → [WFH-2018]
  - Manual de Lombricultura (Literatura/bibliografia/Manual-de-lombricultura.pdf)
    → [ML]
  - Lixiviado de lombriz (Literatura/bibliografia/15_Lixiviado_de_lombriz.pdf)
    → [LX]
"""
from typing import Optional
from app.models.reporte import HumedadCualitativa, OlorTipo


# Estructura de una recomendación
def _rec(texto: str, fuente: str) -> dict:
    return {"texto": texto, "fuente": fuente}


def generar_recomendacion(
    humedad: Optional[HumedadCualitativa],
    olor: Optional[OlorTipo],
    kg_alimento: Optional[float],
    historial_reciente: list[dict],
) -> dict:
    """
    Genera una recomendación contextual basada en los datos del reporte
    y el historial reciente de la unidad.
    Retorna: {"texto": str, "fuente": str}
    """

    # ── Prioridad 1: Condiciones críticas ────────────────────────────────────
    if olor == OlorTipo.putrefaccion:
        return _rec(
            "⚠️ El olor a putrefacción indica exceso de humedad o sobrealimentación. "
            "Detén la alimentación por 3-5 días, agrega material seco (hojas, cartón) "
            "para absorber el exceso de humedad y mejora la aireación.",
            "Edwards et al. (2010) Vermiculture Technology, Cap. 5: "
            "'Problemas y condiciones adversas en vermicompostaje' — "
            "El mal olor es indicador de condiciones anaerobias por exceso "
            "de humedad o sobrealimentación."
        )

    if olor == OlorTipo.acido:
        return _rec(
            "⚠️ El olor ácido puede indicar fermentación activa. "
            "Agrega material carbonoso (cartón seco, hojas secas) para ajustar el "
            "balance C:N y reduce la cantidad de alimento hasta que el olor mejore.",
            "Edwards, C.A. & Arancon, N.Q. (2022). Biology and Ecology of "
            "Earthworms, 4th ed. — El pH óptimo para Eisenia fetida es 6.5-7.5. "
            "El olor ácido indica pH por debajo de 6.0."
        )

    # ── Prioridad 2: Humedad ─────────────────────────────────────────────────
    # Verificar patrón: humedad seca en historial reciente
    humedades_recientes = [r.get("humedad") for r in historial_reciente if r.get("humedad")]
    dias_secos_consecutivos = _contar_consecutivos(humedades_recientes, "seca")

    if humedad == HumedadCualitativa.seca:
        if dias_secos_consecutivos >= 2:
            return _rec(
                f"🚨 Tu contenedor lleva {dias_secos_consecutivos + 1} días con humedad baja. "
                "Riega con agua sin cloro en forma de lluvia fina hasta que el sustrato "
                "quede húmedo al tacto (como esponja exprimida). "
                "Las lombrices pueden migrar o morir si la sequía continúa.",
                "The Worm Farmer's Handbook (2018), Cap. 4: "
                "'La humedad óptima para Eisenia fetida es 70-80%. "
                "La desecación sostenida causa pérdida de población en 48-72 horas.'"
            )
        return _rec(
            "💧 El sustrato está seco. Agrega agua sin cloro en forma de lluvia fina "
            "hasta que el sustrato quede húmedo al tacto. "
            "Evita el riego directo en chorros para no compactar.",
            "Edwards et al. (2010) Vermiculture Technology, Cap. 4: "
            "'La humedad del sustrato debe mantenerse entre 60-80% para "
            "el óptimo funcionamiento de Eisenia fetida.'"
        )

    if humedad == HumedadCualitativa.saturada:
        return _rec(
            "💦 Hay exceso de humedad. Abre la tapa para aireación y agrega "
            "material seco (cartón sin tintas de colores, hojas secas o paja) "
            "para absorber el exceso. Verifica que el drenaje no esté obstruido.",
            "Edwards et al. (2010) Vermiculture Technology, Cap. 5: "
            "'El exceso de agua desplaza el oxígeno del sustrato, generando "
            "condiciones anaerobias adversas para Eisenia fetida.'"
        )

    # ── Prioridad 3: Alimento ────────────────────────────────────────────────
    if kg_alimento is not None and kg_alimento == 0:
        return _rec(
            "🍂 No incorporaste alimento hoy. "
            "Eisenia fetida puede procesar entre 0.5 y 1 vez su propio peso en "
            "alimento por semana. Si no hay disponibilidad, está bien pausar, "
            "pero retoma la alimentación pronto para mantener la producción.",
            "The Worm Farmer's Handbook (2018), Cap. 3: "
            "'Tasa de alimentación recomendada para Eisenia fetida: "
            "0.5-1.0 kg alimento/kg de lombrices por semana.'"
        )

    # ── Por defecto: recomendación de mantenimiento general ──────────────────
    if humedad == HumedadCualitativa.optima and olor in (OlorTipo.sin_olor, OlorTipo.tierra, None):
        return _rec(
            "✅ ¡Todo bien! El sistema está en condiciones óptimas. "
            "Mantén la frecuencia de reportes para detectar cambios a tiempo. "
            "Recuerda revisar si hay producción de lixiviado para recolectar.",
            "Edwards, C.A. & Arancon, N.Q. (2022). Biology and Ecology of "
            "Earthworms — Eisenia fetida en condiciones óptimas (T: 15-25°C, "
            "humedad: 70-80%, pH: 6.5-7.5) alcanza su máxima tasa de reproducción "
            "y procesamiento de materia orgánica."
        )

    # Fallback genérico
    return _rec(
        "Continúa monitoreando la humedad y el olor. "
        "El sistema de reporte temprano es tu mejor herramienta para detectar "
        "problemas antes de que afecten la población de lombrices.",
        "Edwards et al. (2010) Vermiculture Technology — "
        "El monitoreo regular es la práctica más efectiva para el mantenimiento "
        "de sistemas de vermicompostaje descentralizados."
    )


def _contar_consecutivos(lista: list, valor: str) -> int:
    """
    Cuenta cuántos elementos consecutivos desde el inicio de la lista tienen el valor dado.
    La lista está ordenada de más reciente a más antiguo.
    """
    count = 0
    for item in lista:
        if item == valor:
            count += 1
        else:
            break
    return count

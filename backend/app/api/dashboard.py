"""
M5 — Dashboard de triple impacto.
Métricas sociales, ambientales y económicas.
Panel público (sin login) y panel completo (con login).
"""
import json
from fastapi import APIRouter, HTTPException
from sqlalchemy import func

from app.api.deps import CurrentUser, TecnicoOAdmin, DbSession
from app.models.catalogo import ConfiguracionSistema

router = APIRouter(prefix="/dashboard", tags=["M5 — Dashboard de Impacto"])


@router.get(
    "/publico",
    summary="Panel público de impacto (sin login requerido)",
    description="Versión simplificada del dashboard para comunicación comunitaria e inversores.",
)
def dashboard_publico(db: DbSession):
    """
    Retorna las métricas de impacto ambiental calculadas por Celery.
    No requiere autenticación — visible para la comunidad.
    """
    cache = db.query(ConfiguracionSistema).filter(
        ConfiguracionSistema.clave == "cache_metricas_dashboard"
    ).first()

    if not cache:
        # Retornar métricas en cero si aún no se calcularon
        return {
            "kg_residuos_procesados": 0,
            "kg_humus_producido": 0,
            "litros_lixiviado": 0,
            "kg_biomasa": 0,
            "co2_evitado_kg": 0,
            "unidades_activas": 0,
            "participantes_activos": 0,
            "fuente_factor_co2": (
                "IPCC (2006) Guidelines for National Greenhouse Gas Inventories, "
                "Volume 5 Waste, Chapter 3"
            ),
            "ultima_actualizacion": None,
        }

    metricas = json.loads(cache.valor)
    return {
        "kg_residuos_procesados": metricas.get("total_kg_residuos_procesados", 0),
        "kg_humus_producido": metricas.get("total_kg_humus_producido", 0),
        "litros_lixiviado": metricas.get("total_litros_lixiviado", 0),
        "kg_biomasa": metricas.get("total_kg_biomasa", 0),
        "co2_evitado_kg": metricas.get("co2_evitado_kg", 0),
        "unidades_activas": metricas.get("unidades_activas", 0),
        "participantes_activos": metricas.get("total_participantes_activos", 0),
        "fuente_factor_co2": metricas.get("fuente_factor_co2"),
        "ultima_actualizacion": metricas.get("ultima_actualizacion"),
    }


@router.get(
    "/completo",
    summary="Dashboard completo triple impacto (requiere login)",
)
def dashboard_completo(usuario: CurrentUser, db: DbSession):
    """Dashboard completo para admin y técnico con todas las métricas."""
    from app.models.unidad import Unidad, EstadoUnidad, SemaforoActividad
    from app.models.usuario import Usuario, RolUsuario
    from app.models.reporte import ReporteChat
    from app.models.visita import VisitaTecnica
    from app.models.alerta import AlertaGenerada, EstadoAlerta
    from app.models.gamificacion import RankingCache
    from datetime import datetime, timezone

    ahora = datetime.now(timezone.utc)
    periodo_actual = ahora.strftime("%Y-%m")

    # ── Social ────────────────────────────────────────────────────────────────
    total_participantes = db.query(func.count(Usuario.id)).filter(
        Usuario.rol == RolUsuario.productor
    ).scalar()

    participantes_activos = db.query(func.count(Usuario.id)).filter(
        Usuario.rol == RolUsuario.productor,
        Usuario.activo == True,
    ).scalar()

    # ── Unidades por semáforo ─────────────────────────────────────────────────
    semaforos = {
        "verde": db.query(func.count(Unidad.id)).filter(
            Unidad.semaforo == SemaforoActividad.verde,
            Unidad.estado == EstadoUnidad.activa,
        ).scalar(),
        "amarillo": db.query(func.count(Unidad.id)).filter(
            Unidad.semaforo == SemaforoActividad.amarillo,
            Unidad.estado == EstadoUnidad.activa,
        ).scalar(),
        "rojo": db.query(func.count(Unidad.id)).filter(
            Unidad.semaforo == SemaforoActividad.rojo,
            Unidad.estado == EstadoUnidad.activa,
        ).scalar(),
    }

    # ── Alertas activas ───────────────────────────────────────────────────────
    alertas_activas = db.query(func.count(AlertaGenerada.id)).filter(
        AlertaGenerada.estado == EstadoAlerta.activa
    ).scalar()

    # ── Ranking del mes ───────────────────────────────────────────────────────
    ranking = (
        db.query(RankingCache)
        .filter(RankingCache.periodo_mes == periodo_actual)
        .order_by(RankingCache.posicion)
        .limit(10)
        .all()
    )

    # ── Métricas ambientales/económicas desde cache ───────────────────────────
    cache = db.query(ConfiguracionSistema).filter(
        ConfiguracionSistema.clave == "cache_metricas_dashboard"
    ).first()
    metricas_cache = json.loads(cache.valor) if cache else {}

    return {
        "social": {
            "total_participantes": total_participantes,
            "participantes_activos": participantes_activos,
            "tasa_retencion_pct": (
                round(participantes_activos / total_participantes * 100, 1)
                if total_participantes > 0 else 0
            ),
            "unidades_semaforo": semaforos,
            "alertas_activas": alertas_activas,
        },
        "ambiental": {
            "kg_residuos_procesados": metricas_cache.get("total_kg_residuos_procesados", 0),
            "kg_humus_producido": metricas_cache.get("total_kg_humus_producido", 0),
            "litros_lixiviado": metricas_cache.get("total_litros_lixiviado", 0),
            "kg_biomasa": metricas_cache.get("total_kg_biomasa", 0),
            "co2_evitado_kg": metricas_cache.get("co2_evitado_kg", 0),
            "co2_evitado_ton": round(metricas_cache.get("co2_evitado_kg", 0) / 1000, 3),
            "unidades_activas": metricas_cache.get("unidades_activas", 0),
            "fuente_factor_co2": metricas_cache.get("fuente_factor_co2"),
        },
        "ranking_mes": [
            {
                "posicion": r.posicion,
                "usuario_id": r.usuario_id,
                "puntos": float(r.puntos_total),
                "dias_con_reporte": r.dias_con_reporte,
                "kg_producidos": float(r.kg_producidos),
            }
            for r in ranking
        ],
        "ultima_actualizacion": metricas_cache.get("ultima_actualizacion"),
    }

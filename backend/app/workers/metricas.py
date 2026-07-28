"""
Worker de métricas: dashboard triple impacto y rankings de gamificación.
"""
from datetime import datetime, timezone, date
from app.core.celery_app import celery_app


@celery_app.task
def calcular_metricas_impacto():
    """
    Calcula y cachea las métricas del dashboard de impacto (M5).
    Factor CO₂: IPCC 2006 Guidelines, Cap. 3 — residuos orgánicos en vertedero
    emiten ~0.43 kg CO₂eq por kg desviado de vertedero.
    """
    from app.core.database import SessionLocal
    from app.core.config import settings
    from app.models.reporte import ReporteChat
    from app.models.produccion import RegistroCosecha, RegistroLixiviado, RegistroBiomasa
    from app.models.venta import Venta
    from app.models.unidad import Unidad, EstadoUnidad
    from app.models.usuario import Usuario, RolUsuario
    from app.models.catalogo import ConfiguracionSistema
    from sqlalchemy import func

    db = SessionLocal()
    try:
        # Factor CO₂ configurable desde DB (fallback a .env)
        config_factor = db.query(ConfiguracionSistema).filter(
            ConfiguracionSistema.clave == "factor_co2_kg_por_kg_residuo"
        ).first()
        factor_co2 = float(config_factor.valor) if config_factor else settings.FACTOR_CO2_KG_POR_KG_RESIDUO

        # ── Social ────────────────────────────────────────────────────────────
        total_participantes = db.query(Usuario).filter(
            Usuario.rol == RolUsuario.productor,
            Usuario.activo == True,
        ).count()

        # ── Ambiental ─────────────────────────────────────────────────────────
        # Kg de residuos procesados = suma de todos los kg_alimento reportados
        total_kg_residuos = db.query(
            func.coalesce(func.sum(ReporteChat.kg_alimento), 0)
        ).scalar()

        # Kg de humus producido
        total_kg_humus = db.query(
            func.coalesce(func.sum(RegistroCosecha.kg_producidos), 0)
        ).scalar()

        # Litros de lixiviado
        total_litros_lixiviado = db.query(
            func.coalesce(func.sum(RegistroLixiviado.litros_producidos), 0)
        ).scalar()

        # Kg de biomasa
        total_kg_biomasa = db.query(
            func.coalesce(func.sum(RegistroBiomasa.kg_biomasa_fresca), 0)
        ).scalar()

        # CO₂ equivalente evitado
        co2_evitado_kg = float(total_kg_residuos) * factor_co2

        # Unidades operativas
        unidades_activas = db.query(Unidad).filter(
            Unidad.estado == EstadoUnidad.activa
        ).count()

        # ── Guardar en ConfiguracionSistema como cache ────────────────────────
        metricas = {
            "total_participantes_activos": total_participantes,
            "total_kg_residuos_procesados": float(total_kg_residuos),
            "total_kg_humus_producido": float(total_kg_humus),
            "total_litros_lixiviado": float(total_litros_lixiviado),
            "total_kg_biomasa": float(total_kg_biomasa),
            "co2_evitado_kg": co2_evitado_kg,
            "unidades_activas": unidades_activas,
            "factor_co2_usado": factor_co2,
            "fuente_factor_co2": (
                "IPCC (2006) Guidelines for National Greenhouse Gas Inventories, "
                "Volume 5 Waste, Chapter 3: Solid Waste Disposal. "
                "Factor de emisión CH₄ para residuos orgánicos en vertedero."
            ),
            "ultima_actualizacion": datetime.now(timezone.utc).isoformat(),
        }

        import json
        cache = db.query(ConfiguracionSistema).filter(
            ConfiguracionSistema.clave == "cache_metricas_dashboard"
        ).first()
        if cache:
            cache.valor = json.dumps(metricas)
        else:
            from app.models.catalogo import ConfiguracionSistema
            nueva = ConfiguracionSistema(
                clave="cache_metricas_dashboard",
                valor=json.dumps(metricas),
                tipo="json",
                descripcion="Cache de métricas del dashboard de impacto (calculado por Celery)",
            )
            db.add(nueva)

        db.commit()

    except Exception as e:
        db.rollback()
        raise e
    finally:
        db.close()


@celery_app.task
def actualizar_rankings_gamificacion():
    """
    Recalcula el ranking mensual de participantes.
    Score = (dias_con_reporte * 3) + (total_kg_producidos * 1) + (racha_dias * 2)
    """
    from app.core.database import SessionLocal
    from app.models.gamificacion import RankingCache
    from app.models.usuario import Usuario, RolUsuario
    from app.models.reporte import ReporteChat
    from app.models.produccion import RegistroCosecha
    from sqlalchemy import func, and_
    from datetime import timedelta

    db = SessionLocal()
    try:
        ahora = datetime.now(timezone.utc)
        periodo = ahora.strftime("%Y-%m")
        inicio_mes = ahora.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

        productores = db.query(Usuario).filter(
            Usuario.rol == RolUsuario.productor,
            Usuario.activo == True,
        ).all()

        rankings = []
        for usuario in productores:
            # Días con al menos un reporte este mes
            dias_con_reporte = db.query(
                func.count(func.distinct(func.date(ReporteChat.fecha_reporte)))
            ).filter(
                ReporteChat.usuario_id == usuario.id,
                ReporteChat.fecha_reporte >= inicio_mes,
            ).scalar() or 0

            # Total de reportes
            total_reportes = db.query(func.count(ReporteChat.id)).filter(
                ReporteChat.usuario_id == usuario.id,
                ReporteChat.fecha_reporte >= inicio_mes,
            ).scalar() or 0

            # Kg producidos este mes (humus)
            kg_mes = db.query(
                func.coalesce(func.sum(RegistroCosecha.kg_producidos), 0)
            ).join(
                ReporteChat, ReporteChat.unidad_id == RegistroCosecha.unidad_id, isouter=True
            ).filter(
                RegistroCosecha.usuario_id == usuario.id,
                RegistroCosecha.fecha_cosecha >= inicio_mes.date(),
            ).scalar() or 0

            # Score compuesto
            score = (dias_con_reporte * 3) + (float(kg_mes) * 1) + (total_reportes * 0.5)

            rankings.append({
                "usuario_id": usuario.id,
                "puntos_total": round(score, 2),
                "dias_con_reporte": dias_con_reporte,
                "total_reportes": total_reportes,
                "kg_producidos": float(kg_mes),
            })

        # Ordenar por puntos y asignar posición
        rankings.sort(key=lambda x: x["puntos_total"], reverse=True)

        # Limpiar ranking del periodo y reinsertar
        db.query(RankingCache).filter(RankingCache.periodo_mes == periodo).delete()

        for pos, data in enumerate(rankings, start=1):
            entry = RankingCache(
                periodo_mes=periodo,
                usuario_id=data["usuario_id"],
                posicion=pos,
                puntos_total=data["puntos_total"],
                dias_con_reporte=data["dias_con_reporte"],
                total_reportes=data["total_reportes"],
                kg_producidos=data["kg_producidos"],
                racha_actual_dias=0,  # simplificado en V1
            )
            db.add(entry)

        db.commit()

    except Exception as e:
        db.rollback()
        raise e
    finally:
        db.close()

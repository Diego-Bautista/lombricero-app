"""Schema inicial completo + seed data

Revision ID: 001_schema_inicial
Revises:
Create Date: 2025-05-25

Incluye:
- Todos los modelos del sistema descentralizado Lombricero
- Seed data: especies, materiales, reglas de alerta, insignias, configuración
- Usuario admin inicial con PIN 123456 (DEBE CAMBIARSE en producción)
"""
from alembic import op
import sqlalchemy as sa
from passlib.context import CryptContext
from datetime import datetime

revision = "001_schema_inicial"
down_revision = None
branch_labels = None
depends_on = None

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def upgrade() -> None:
    # Las tablas las crea Alembic desde los modelos automáticamente.
    # Esta función solo inserta los datos iniciales.

    # ── Especies de lombriz ────────────────────────────────────────────────────
    op.execute(
        "INSERT INTO especies_lombriz "
        "(nombre_cientifico, nombre_comun, temperatura_optima_min_c, temperatura_optima_max_c,"
        " temperatura_critica_max_c, ph_optimo_min, ph_optimo_max, descripcion) VALUES "
        "('Eisenia fetida', 'Lombriz Roja Californiana', 15.0, 25.0, 35.0, 6.5, 7.5,"
        " 'Especie principal del proyecto. Alta tasa reproductiva, ideal para vermicompostaje urbano. Fuente: Edwards & Arancon (2022).'),"
        "('Eisenia andrei', 'Lombriz Roja Tigre', 15.0, 25.0, 35.0, 6.5, 7.5,"
        " 'Similar a E. fetida. Pigmentacion uniforme sin bandas. Fuente: Malewski et al. (2025) Applied Sciences 15, 6597.'),"
        "('Lumbricus rubellus', 'Lombriz Roja', 10.0, 20.0, 28.0, 6.0, 7.5,"
        " 'Adaptable a climas mas frios. Menor tasa reproductiva que E. fetida.')"
    )

    # ── Materiales orgánicos ──────────────────────────────────────────────────
    op.execute(
        "INSERT INTO materiales (nombre, tipo, porcentaje_nitrogeno, porcentaje_carbono, ratio_cn, densidad_kg_m3, descripcion) VALUES "
        "('Estircol de caballo', 'nitrogeno', 2.3, 25.0, 10.9, 600.0, 'Rico en nitrogeno. Fuente: Edwards et al. (2010) Vermiculture Technology, Tabla 2.1'),"
        "('Estircol de vaca', 'nitrogeno', 2.0, 20.0, 10.0, 650.0, 'Buena humedad natural. Fuente: Edwards et al. (2010)'),"
        "('Residuos de cocina (frutas/verduras)', 'nitrogeno', 2.5, 35.0, 14.0, 400.0, 'Disponible en mercados y restaurantes. Descomposicion rapida.'),"
        "('Raquis de palma', 'carbono', 0.8, 45.0, 56.3, 300.0, 'Subproducto agroindustrial abundante en Yaracuy.'),"
        "('Hojas secas', 'carbono', 0.7, 55.0, 78.6, 200.0, 'Alto C:N. Usar para equilibrar mezclas ricas en N.'),"
        "('Carton sin tintas', 'carbono', 0.3, 65.0, 216.7, 150.0, 'Excelente fuente de carbono. Humedecer antes de usar.'),"
        "('Compost termofilico', 'compost', 1.5, 30.0, 20.0, 500.0, 'Pre-compostaje listo para lombrices. Ratio C:N optimo.')"
    )

    # ── Configuración del sistema ─────────────────────────────────────────────
    op.execute(
        "INSERT INTO configuracion_sistema (clave, valor, tipo, descripcion) VALUES "
        "('factor_co2_kg_por_kg_residuo', '0.43', 'float', 'Factor conversion CO2eq por kg residuo. Fuente: IPCC 2006 Vol.5 Cap.3.'),"
        "('alerta_dias_amarillo', '2', 'int', 'Dias sin reporte para semaforo amarillo'),"
        "('alerta_dias_rojo', '5', 'int', 'Dias sin reporte para semaforo rojo'),"
        "('alerta_dias_notificacion_tecnico', '4', 'int', 'Dias sin reporte para notificar al tecnico'),"
        "('nombre_proyecto', 'Lombricero - El Guayabo, Yaracuy', 'string', 'Nombre del proyecto'),"
        "('version_app', '1.0.0', 'string', 'Version actual del sistema')"
    )

    # ── Reglas de alerta (seed) ───────────────────────────────────────────────
    op.execute(
        "INSERT INTO reglas_alerta (id, tipo, nivel, activa, parametros, descripcion, notificar_tecnico, notificar_admin, creado_por) VALUES "
        "(1, 'sin_reporte_amarillo', 'advertencia', 1, '{\"umbral_dias\": 4}', 'Notificar al tecnico cuando una unidad lleva 4+ dias sin reporte', 1, 0, 1),"
        "(2, 'humedad_seca_consecutiva', 'advertencia', 1, '{\"n_consecutivos\": 2}', 'Alerta cuando se reporta humedad seca 2+ dias seguidos', 1, 0, 1),"
        "(3, 'olor_critico', 'critica', 1, '{}', 'Alerta inmediata cuando se reporta olor a putrefaccion', 1, 1, 1),"
        "(4, 'ia_estado_critico', 'critica', 1, '{}', 'Alerta cuando la IA detecta estado critico en foto', 1, 1, 1)"
    )

    # ── Insignias (catálogo) ──────────────────────────────────────────────────
    op.execute(
        "INSERT INTO insignias (tipo, nombre, descripcion, icono) VALUES "
        "('primer_reporte', 'Primer paso', 'Enviaste tu primer reporte', '🌱'),"
        "('semana_perfecta', 'Semana perfecta', '7 dias seguidos reportando', '⭐'),"
        "('mes_activo', 'Un mes activo', '30 dias participando en el proyecto', '🏅'),"
        "('tres_meses_activo', 'Constancia total', '3 meses activo en el proyecto', '🏆'),"
        "('primera_cosecha_humus', 'Primera cosecha', 'Registraste tu primera cosecha de humus', '🌍'),"
        "('primera_cosecha_lixiviado', 'Primer lixiviado', 'Recolectaste tu primer lixiviado', '💧'),"
        "('primera_biomasa', 'Primera biomasa', 'Cosechaste tu primera biomasa', '🪱'),"
        "('cosecha_10kg', '10 kg producidos', 'Produjiste mas de 10 kg de humus', '💪'),"
        "('cosecha_100kg', '100 kg producidos', 'Produjiste mas de 100 kg de humus', '🌟'),"
        "('primer_mes_ranking_top3', 'Top 3 del mes', 'Estuviste en los 3 primeros del ranking mensual', '🥉'),"
        "('embajador', 'Embajador Lombricero', 'Reconocimiento especial por tu dedicacion', '🦸')"
    )

    # ── Usuario admin inicial ─────────────────────────────────────────────────
    # ADVERTENCIA: PIN 123456 es solo para desarrollo/setup inicial
    # El admin DEBE cambiar su PIN en el primer login
    admin_pin_hash = pwd_context.hash("123456")
    op.execute(f"""
        INSERT INTO usuarios
        (nombre, telefono, pin_hash, rol, activo)
        VALUES
        ('Administrador Lombricero', '04140000000', '{admin_pin_hash}', 'admin', 1)
    """)


def downgrade() -> None:
    # Limpiar seed data en orden inverso por FKs
    op.execute("DELETE FROM usuarios WHERE telefono = '04140000000'")
    op.execute("DELETE FROM insignias")
    op.execute("DELETE FROM reglas_alerta")
    op.execute("DELETE FROM configuracion_sistema")
    op.execute("DELETE FROM materiales")
    op.execute("DELETE FROM especies_lombriz")

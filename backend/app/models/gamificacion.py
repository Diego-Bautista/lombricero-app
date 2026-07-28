"""
Modelos de Gamificación Comunitaria.
Ranking de participantes por consistencia y producción.
Insignias por hitos operativos.
"""
import enum
from datetime import datetime
from sqlalchemy import (
    Integer, String, Boolean, Enum, DateTime,
    Numeric, Text, ForeignKey, JSON, func, Index, UniqueConstraint
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base


class TipoInsignia(str, enum.Enum):
    # Consistencia
    primer_reporte = "primer_reporte"             # Primer reporte enviado
    semana_perfecta = "semana_perfecta"           # 7 días consecutivos reportando
    mes_activo = "mes_activo"                     # 30 días activo
    tres_meses_activo = "tres_meses_activo"
    # Producción
    primera_cosecha_humus = "primera_cosecha_humus"
    primera_cosecha_lixiviado = "primera_cosecha_lixiviado"
    primera_biomasa = "primera_biomasa"
    cosecha_10kg = "cosecha_10kg"
    cosecha_100kg = "cosecha_100kg"
    # Comunidad
    primer_mes_ranking_top3 = "primer_mes_ranking_top3"
    embajador = "embajador"                        # asignada manualmente por admin


class Insignia(Base):
    """
    Definición de una insignia (catálogo).
    """
    __tablename__ = "insignias"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    tipo: Mapped[TipoInsignia] = mapped_column(
        Enum(TipoInsignia), nullable=False, unique=True
    )
    nombre: Mapped[str] = mapped_column(String(100), nullable=False)
    descripcion: Mapped[str] = mapped_column(String(300), nullable=False)
    icono: Mapped[str] = mapped_column(
        String(10), nullable=False, default="🏅",
        comment="Emoji o nombre del icono"
    )
    activa: Mapped[bool] = mapped_column(Boolean, default=True)

    logros: Mapped[list["LogroParticipante"]] = relationship(
        "LogroParticipante", back_populates="insignia"
    )


class LogroParticipante(Base):
    """
    Registro de cuándo un participante ganó una insignia.
    """
    __tablename__ = "logros_participantes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    usuario_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("usuarios.id"), nullable=False
    )
    insignia_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("insignias.id"), nullable=False
    )
    fecha_logro: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False
    )
    contexto: Mapped[dict | None] = mapped_column(
        JSON, nullable=True,
        comment='Ej: {"dias_consecutivos": 30, "unidad_id": 5}'
    )

    insignia: Mapped["Insignia"] = relationship("Insignia", back_populates="logros")

    __table_args__ = (
        UniqueConstraint("usuario_id", "insignia_id", name="uq_logro_usuario_insignia"),
        Index("idx_logros_usuario", "usuario_id"),
    )


class RankingCache(Base):
    """
    Cache del ranking mensual calculado por Celery.
    Se recalcula cada hora y se lee desde aquí (evita consultas pesadas en tiempo real).
    """
    __tablename__ = "ranking_cache"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    periodo_mes: Mapped[str] = mapped_column(
        String(7), nullable=False,
        comment="Formato YYYY-MM. Ej: 2025-07"
    )
    usuario_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("usuarios.id"), nullable=False
    )

    # Métricas del ranking
    posicion: Mapped[int] = mapped_column(Integer, nullable=False)
    puntos_total: Mapped[float] = mapped_column(
        Numeric(10, 2), nullable=False, default=0,
        comment="Score compuesto: reportes + producción + consistencia"
    )
    dias_con_reporte: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    total_reportes: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    kg_producidos: Mapped[float] = mapped_column(
        Numeric(10, 2), nullable=False, default=0
    )
    racha_actual_dias: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0,
        comment="Días consecutivos con al menos un reporte"
    )

    fecha_calculo: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now(), nullable=False
    )

    __table_args__ = (
        UniqueConstraint("periodo_mes", "usuario_id", name="uq_ranking_periodo_usuario"),
        Index("idx_ranking_periodo_posicion", "periodo_mes", "posicion"),
    )

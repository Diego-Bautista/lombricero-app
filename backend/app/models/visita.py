"""
Modelo de Visita Técnica (M3).
El técnico registra visitas de campo con puntuación de cumplimiento.
"""
from datetime import date, datetime
from sqlalchemy import (
    Integer, String, DateTime, Date,
    Numeric, Text, ForeignKey, func, Index, CheckConstraint
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base


class VisitaTecnica(Base):
    __tablename__ = "visitas_tecnicas"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    unidad_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("unidades.id"), nullable=False
    )
    tecnico_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("usuarios.id"), nullable=False,
        comment="FK a usuarios con rol=tecnico"
    )

    fecha_visita: Mapped[date] = mapped_column(Date, nullable=False)
    puntuacion_cumplimiento: Mapped[int | None] = mapped_column(
        Integer, nullable=True,
        comment="0-100: qué tan bien sigue el participante las prácticas recomendadas"
    )

    # Observaciones técnicas
    observaciones: Mapped[str | None] = mapped_column(Text, nullable=True)
    foto_url: Mapped[str | None] = mapped_column(String(500), nullable=True)

    # Resultado del análisis visual (M6 desde campo)
    resultado_ia_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("resultados_ia.id"), nullable=True
    )

    # Próxima visita programada
    proxima_visita_fecha: Mapped[date | None] = mapped_column(
        Date, nullable=True
    )

    fecha_registro: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False
    )

    unidad: Mapped["Unidad"] = relationship("Unidad", back_populates="visitas")
    tecnico: Mapped["Usuario"] = relationship(
        "Usuario", back_populates="visitas_realizadas"
    )

    __table_args__ = (
        Index("idx_visitas_unidad_fecha", "unidad_id", "fecha_visita"),
        Index("idx_visitas_tecnico", "tecnico_id"),
        CheckConstraint(
            "puntuacion_cumplimiento IS NULL OR "
            "(puntuacion_cumplimiento >= 0 AND puntuacion_cumplimiento <= 100)",
            name="chk_puntuacion_rango"
        ),
    )

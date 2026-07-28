"""
Modelo de Participante comunitario (extiende Usuario con datos del proyecto).
Un Participante siempre tiene rol=productor en Usuario.
"""
from datetime import date, datetime
from sqlalchemy import (
    Integer, String, Boolean, DateTime, Date,
    Text, ForeignKey, func, Index
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.usuario import Usuario


class Participante(Base):
    """
    Datos adicionales del proyecto para usuarios con rol=productor.
    Separado de Usuario para no contaminar el modelo de autenticación.
    """
    __tablename__ = "participantes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    usuario_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("usuarios.id"), nullable=False, unique=True
    )

    # Datos personales adicionales
    cedula: Mapped[str | None] = mapped_column(
        String(15), nullable=True,
        comment="Cédula venezolana (V-XXXXXXXX o E-XXXXXXXX)"
    )
    direccion_hogar: Mapped[str | None] = mapped_column(String(300), nullable=True)
    parroquia: Mapped[str | None] = mapped_column(String(100), nullable=True)
    municipio: Mapped[str | None] = mapped_column(String(100), nullable=True)

    # Datos del proyecto
    fecha_ingreso: Mapped[date | None] = mapped_column(
        Date, nullable=True,
        comment="Fecha de incorporación al proyecto"
    )
    fecha_primera_unidad: Mapped[date | None] = mapped_column(Date, nullable=True)
    activo_proyecto: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Asignación técnica
    tecnico_asignado_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("usuarios.id"), nullable=True,
        comment="Técnico responsable de este participante"
    )

    # Notas del técnico
    notas_tecnico: Mapped[str | None] = mapped_column(Text, nullable=True)

    fecha_creacion: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False
    )
    fecha_modificacion: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now(), nullable=False
    )

    # Relaciones
    usuario: Mapped["Usuario"] = relationship(
        "Usuario",
        foreign_keys=[usuario_id],
        lazy="select",
    )

    __table_args__ = (
        Index("idx_participantes_usuario", "usuario_id"),
        Index("idx_participantes_tecnico", "tecnico_asignado_id"),
        Index("idx_participantes_activo", "activo_proyecto"),
    )

"""
Modelos de Alertas Predictivas.
ReglaAlerta: reglas configurables por admin.
AlertaGenerada: instancias disparadas por Celery.
"""
import enum
from datetime import datetime
from sqlalchemy import (
    Integer, String, Boolean, Enum, DateTime,
    Numeric, Text, ForeignKey, JSON, func, Index
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base


class TipoAlerta(str, enum.Enum):
    # Basadas en reporte
    sin_reporte_amarillo = "sin_reporte_amarillo"   # N días sin reporte
    sin_reporte_rojo = "sin_reporte_rojo"
    # Basadas en condición de reporte
    humedad_seca_consecutiva = "humedad_seca_consecutiva"  # N días con humedad seca
    olor_critico = "olor_critico"                  # olor putrefacción reportado
    # Basadas en IA
    ia_estado_critico = "ia_estado_critico"        # modelo IA detectó estado crítico
    # Basadas en producción
    sin_cosecha_dias = "sin_cosecha_dias"           # N días sin registrar cosecha


class NivelAlerta(str, enum.Enum):
    info = "info"
    advertencia = "advertencia"
    critica = "critica"


class EstadoAlerta(str, enum.Enum):
    activa = "activa"
    atendida = "atendida"
    ignorada = "ignorada"


class ReglaAlerta(Base):
    """
    Reglas configurables por el admin.
    Celery las evalúa periódicamente.
    """
    __tablename__ = "reglas_alerta"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    tipo: Mapped[TipoAlerta] = mapped_column(Enum(TipoAlerta), nullable=False)
    nivel: Mapped[NivelAlerta] = mapped_column(Enum(NivelAlerta), nullable=False)
    activa: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    # Parámetro de la regla (ej: umbral_dias=4 para sin_reporte)
    parametros: Mapped[dict] = mapped_column(
        JSON, nullable=False, default=dict,
        comment='Ej: {"umbral_dias": 4} o {"n_consecutivos": 2}'
    )

    descripcion: Mapped[str] = mapped_column(
        String(300), nullable=False,
        comment="Descripción legible de la regla"
    )

    # Destinatario de la notificación
    notificar_tecnico: Mapped[bool] = mapped_column(Boolean, default=True)
    notificar_admin: Mapped[bool] = mapped_column(Boolean, default=False)

    creado_por: Mapped[int] = mapped_column(
        Integer, ForeignKey("usuarios.id"), nullable=False
    )
    fecha_creacion: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False
    )

    alertas_generadas: Mapped[list["AlertaGenerada"]] = relationship(
        "AlertaGenerada", back_populates="regla"
    )


class AlertaGenerada(Base):
    """
    Una alerta concreta disparada por Celery para una unidad específica.
    """
    __tablename__ = "alertas_generadas"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    regla_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("reglas_alerta.id"), nullable=False
    )
    unidad_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("unidades.id"), nullable=False
    )

    # Contexto que disparó la alerta
    contexto: Mapped[dict] = mapped_column(
        JSON, nullable=False, default=dict,
        comment='Ej: {"dias_sin_reporte": 5, "ultimo_reporte": "2025-05-20"}'
    )

    mensaje: Mapped[str] = mapped_column(
        Text, nullable=False,
        comment="Mensaje legible para el técnico/admin"
    )
    estado: Mapped[EstadoAlerta] = mapped_column(
        Enum(EstadoAlerta), nullable=False, default=EstadoAlerta.activa
    )

    # Quién la atendió (si corresponde)
    atendida_por: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("usuarios.id"), nullable=True
    )
    fecha_atencion: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    notas_atencion: Mapped[str | None] = mapped_column(Text, nullable=True)

    fecha_generacion: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False
    )

    regla: Mapped["ReglaAlerta"] = relationship(
        "ReglaAlerta", back_populates="alertas_generadas"
    )
    unidad: Mapped["Unidad"] = relationship("Unidad", back_populates="alertas")

    __table_args__ = (
        Index("idx_alertas_unidad", "unidad_id"),
        Index("idx_alertas_estado", "estado"),
        Index("idx_alertas_fecha", "fecha_generacion"),
    )

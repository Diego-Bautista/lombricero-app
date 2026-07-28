"""
Modelos para el chat de reporte (M1).
ReporteChat: un wizard completo de 6 pasos guardado como unidad atómica.
ResultadoIA: resultado del análisis de imagen via Vision API.
"""
import enum
from datetime import datetime
from sqlalchemy import (
    Integer, String, Boolean, Enum, DateTime, Date,
    Numeric, Text, ForeignKey, func, Index, JSON
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base


class HumedadCualitativa(str, enum.Enum):
    seca = "seca"       # polvoriento, necesita agua
    optima = "optima"   # húmedo al tacto, perfecto
    saturada = "saturada"  # escurre agua, exceso


class OlorTipo(str, enum.Enum):
    sin_olor = "sin_olor"
    tierra = "tierra"       # olor a tierra fresca, normal
    acido = "acido"         # olor ácido/fermentado — atención
    putrefaccion = "putrefaccion"  # olor a podrido — crítico


class EstadoReporte(str, enum.Enum):
    borrador = "borrador"   # en IndexedDB, no sincronizado
    sincronizado = "sincronizado"
    procesando_ia = "procesando_ia"
    completado = "completado"


class ReporteChat(Base):
    """
    Un reporte completo enviado por un participante.
    Cada campo corresponde a una pregunta del wizard de 6 pasos.
    Se guarda completo en IndexedDB y se envía en batch al sincronizar.
    """
    __tablename__ = "reportes_chat"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # UUID generado en el cliente para deduplicación offline
    uuid_cliente: Mapped[str] = mapped_column(
        String(36), unique=True, nullable=False,
        comment="UUID v4 generado en el dispositivo antes de sincronizar"
    )

    # Referencias
    unidad_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("unidades.id"), nullable=False
    )
    usuario_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("usuarios.id"), nullable=False
    )

    # ── Paso 1: Alimento ─────────────────────────────────────────────────────
    kg_alimento: Mapped[float | None] = mapped_column(
        Numeric(8, 2), nullable=True,
        comment="Kg de alimento incorporado hoy"
    )
    tipo_alimento: Mapped[str | None] = mapped_column(
        String(200), nullable=True,
        comment="Descripción del alimento (texto libre o seleccionado)"
    )

    # ── Paso 2: Humedad ──────────────────────────────────────────────────────
    humedad: Mapped[HumedadCualitativa | None] = mapped_column(
        Enum(HumedadCualitativa), nullable=True
    )

    # ── Paso 3: Olor ─────────────────────────────────────────────────────────
    olor: Mapped[OlorTipo | None] = mapped_column(
        Enum(OlorTipo), nullable=True
    )

    # ── Paso 4: Incidencias ──────────────────────────────────────────────────
    incidencia_texto: Mapped[str | None] = mapped_column(
        String(500), nullable=True,
        comment="Texto libre del participante (campo opcional)"
    )

    # ── Paso 5: Foto ─────────────────────────────────────────────────────────
    foto_url: Mapped[str | None] = mapped_column(
        String(500), nullable=True,
        comment="URL en almacenamiento del servidor después de upload"
    )
    foto_kb: Mapped[int | None] = mapped_column(
        Integer, nullable=True,
        comment="Tamaño de la foto comprimida en KB (≤500KB)"
    )

    # ── Resultado IA (paso 5 → M6) ───────────────────────────────────────────
    resultado_ia_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("resultados_ia.id"), nullable=True
    )

    # ── Recomendación contextual (generada al cerrar el reporte) ─────────────
    recomendacion_texto: Mapped[str | None] = mapped_column(
        Text, nullable=True,
        comment="Recomendación generada con cita bibliográfica"
    )
    recomendacion_fuente: Mapped[str | None] = mapped_column(
        String(300), nullable=True,
        comment="Ej: Edwards et al. (2010) Vermiculture Technology, Cap. 4"
    )

    # ── Estado y sincronización ──────────────────────────────────────────────
    estado: Mapped[EstadoReporte] = mapped_column(
        Enum(EstadoReporte), nullable=False, default=EstadoReporte.sincronizado
    )

    # Fechas
    fecha_reporte: Mapped[datetime] = mapped_column(
        DateTime, nullable=False,
        comment="Fecha real del reporte (puede ser offline = pasada)"
    )
    fecha_sincronizacion: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False
    )

    # Relaciones
    unidad: Mapped["Unidad"] = relationship("Unidad", back_populates="reportes")
    usuario: Mapped["Usuario"] = relationship("Usuario", back_populates="reportes")
    resultado_ia: Mapped["ResultadoIA | None"] = relationship(
        "ResultadoIA", back_populates="reporte", foreign_keys=[resultado_ia_id]
    )

    __table_args__ = (
        Index("idx_reportes_unidad_fecha", "unidad_id", "fecha_reporte"),
        Index("idx_reportes_usuario", "usuario_id"),
        Index("idx_reportes_estado", "estado"),
        Index("idx_reportes_uuid", "uuid_cliente"),
    )

    def __repr__(self) -> str:
        return f"<ReporteChat id={self.id} unidad={self.unidad_id} fecha={self.fecha_reporte}>"


class EstadoSaludIA(str, enum.Enum):
    saludable = "saludable"   # todo bien
    atencion = "atencion"     # señales de estrés, monitorear
    critico = "critico"       # acción inmediata requerida
    no_determinado = "no_determinado"  # imagen no clara o sin lombrices visibles


class ResultadoIA(Base):
    """
    Resultado del análisis de imagen via Claude Vision API.
    Basado en la metodología de Malewski et al. (2025) para identificación de E. fetida
    y en Edwards & Arancon (2022) para evaluación de salud.
    """
    __tablename__ = "resultados_ia"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    foto_url: Mapped[str] = mapped_column(String(500), nullable=False)

    # Clasificación
    estado_salud: Mapped[EstadoSaludIA] = mapped_column(
        Enum(EstadoSaludIA), nullable=False
    )
    especie_detectada: Mapped[str | None] = mapped_column(
        String(100), nullable=True,
        comment="Ej: Eisenia fetida (Malewski et al., 2025)"
    )
    confianza_pct: Mapped[float | None] = mapped_column(
        Numeric(5, 2), nullable=True,
        comment="Nivel de confianza del modelo 0-100"
    )

    # Hallazgos
    hallazgos_tecnicos: Mapped[dict | None] = mapped_column(
        JSON, nullable=True,
        comment="JSON con detalles técnicos para el técnico/admin"
    )

    # Respuesta para el participante (lenguaje simple)
    mensaje_participante: Mapped[str] = mapped_column(
        Text, nullable=False,
        comment="Ej: Tus lombrices están saludables ✓"
    )
    accion_recomendada: Mapped[str | None] = mapped_column(
        Text, nullable=True,
        comment="Acción concreta en lenguaje simple"
    )
    fuente_bibliografica: Mapped[str | None] = mapped_column(
        String(400), nullable=True,
        comment="Cita de Literatura/ que respalda la recomendación"
    )

    # Alerta automática
    requiere_alerta: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False,
        comment="TRUE si estado=critico → Celery dispara notificación al técnico"
    )

    # Metadatos
    modelo_usado: Mapped[str] = mapped_column(
        String(100), nullable=False, default="claude-3-5-sonnet",
        comment="Versión del modelo de IA usado"
    )
    fecha_analisis: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False
    )

    # Relación inversa
    reporte: Mapped["ReporteChat | None"] = relationship(
        "ReporteChat", back_populates="resultado_ia",
        foreign_keys="ReporteChat.resultado_ia_id"
    )

    __table_args__ = (
        Index("idx_ia_estado_salud", "estado_salud"),
        Index("idx_ia_requiere_alerta", "requiere_alerta"),
    )

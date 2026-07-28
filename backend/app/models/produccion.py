"""
Modelos de Producción y Cosecha (M4).
Tres flujos diferenciados:
  1. Humus de lombriz (sólido) → RegistroCosecha
  2. Lixiviado (líquido)       → RegistroLixiviado
  3. Biomasa / Harina          → RegistroBiomasa + RegistroProcesamiento
Más Inventario consolidado por producto.
"""
import enum
from datetime import date, datetime
from sqlalchemy import (
    Integer, String, Boolean, Enum, DateTime, Date,
    Numeric, Text, ForeignKey, func, Index, CheckConstraint
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base


class CalidadHumus(str, enum.Enum):
    premium = "premium"
    estandar = "estandar"
    segunda = "segunda"


class EstadoInventario(str, enum.Enum):
    disponible = "disponible"
    reservado = "reservado"
    vendido = "vendido"


# ── 1. Humus de lombriz ───────────────────────────────────────────────────────

class RegistroCosecha(Base):
    """
    Cosecha de humus de lombriz sólido.
    Fuente: Edwards et al. (2010) Vermiculture Technology — Cap. 9 (Harvesting)
    """
    __tablename__ = "registro_cosecha_humus"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    uuid_cliente: Mapped[str] = mapped_column(String(36), unique=True, nullable=False)

    unidad_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("unidades.id"), nullable=False
    )
    usuario_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("usuarios.id"), nullable=False
    )

    fecha_cosecha: Mapped[date] = mapped_column(Date, nullable=False)
    kg_producidos: Mapped[float] = mapped_column(
        Numeric(10, 2), nullable=False,
        comment="Kg de humus cosechado"
    )
    humedad_pct: Mapped[float | None] = mapped_column(
        Numeric(5, 2), nullable=True,
        comment="% de humedad del humus (si se mide)"
    )
    calidad: Mapped[CalidadHumus | None] = mapped_column(
        Enum(CalidadHumus), nullable=True
    )
    lote_codigo: Mapped[str | None] = mapped_column(
        String(50), nullable=True,
        comment="Ej: LOTE-HUM-2025-001 para trazabilidad"
    )
    observaciones: Mapped[str | None] = mapped_column(Text, nullable=True)

    fecha_registro: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False
    )

    unidad: Mapped["Unidad"] = relationship("Unidad", back_populates="cosechas_humus")

    __table_args__ = (
        Index("idx_cosecha_humus_unidad_fecha", "unidad_id", "fecha_cosecha"),
        CheckConstraint("kg_producidos > 0", name="chk_cosecha_kg_positivo"),
    )


# ── 2. Lixiviado ─────────────────────────────────────────────────────────────

class RegistroLixiviado(Base):
    """
    Registro de producción de lixiviado (fertilizante líquido).
    Fuente: 15_Lixiviado_de_lombriz.pdf (Literatura/bibliografia/)
    """
    __tablename__ = "registro_lixiviado"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    uuid_cliente: Mapped[str] = mapped_column(String(36), unique=True, nullable=False)

    unidad_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("unidades.id"), nullable=False
    )
    usuario_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("usuarios.id"), nullable=False
    )

    fecha_recoleccion: Mapped[date] = mapped_column(Date, nullable=False)
    litros_producidos: Mapped[float] = mapped_column(
        Numeric(10, 2), nullable=False,
        comment="Litros de lixiviado recolectados"
    )
    dilusion_recomendada: Mapped[str | None] = mapped_column(
        String(50), nullable=True,
        comment="Ej: 1:10 para aplicación foliar"
    )
    lote_codigo: Mapped[str | None] = mapped_column(String(50), nullable=True)
    observaciones: Mapped[str | None] = mapped_column(Text, nullable=True)

    fecha_registro: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False
    )

    unidad: Mapped["Unidad"] = relationship("Unidad", back_populates="registros_lixiviado")

    __table_args__ = (
        Index("idx_lixiviado_unidad_fecha", "unidad_id", "fecha_recoleccion"),
        CheckConstraint("litros_producidos > 0", name="chk_lixiviado_litros_positivo"),
    )


# ── 3a. Biomasa de lombriz ────────────────────────────────────────────────────

class RegistroBiomasa(Base):
    """
    Cosecha de biomasa de lombriz (antes de procesar a harina).
    Fuente: harina_lombriz.pdf + Determinacion_de_la_composicion_quimica... (Literatura/)
    """
    __tablename__ = "registro_biomasa"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    uuid_cliente: Mapped[str] = mapped_column(String(36), unique=True, nullable=False)

    unidad_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("unidades.id"), nullable=False
    )
    usuario_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("usuarios.id"), nullable=False
    )

    fecha_cosecha: Mapped[date] = mapped_column(Date, nullable=False)
    kg_biomasa_fresca: Mapped[float] = mapped_column(
        Numeric(10, 2), nullable=False,
        comment="Kg de lombriz viva cosechada"
    )
    lote_codigo: Mapped[str | None] = mapped_column(String(50), nullable=True)
    observaciones: Mapped[str | None] = mapped_column(Text, nullable=True)

    fecha_registro: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False
    )

    unidad: Mapped["Unidad"] = relationship("Unidad", back_populates="registros_biomasa")
    procesamiento: Mapped["RegistroProcesamiento | None"] = relationship(
        "RegistroProcesamiento", back_populates="biomasa_origen"
    )

    __table_args__ = (
        Index("idx_biomasa_unidad_fecha", "unidad_id", "fecha_cosecha"),
        CheckConstraint("kg_biomasa_fresca > 0", name="chk_biomasa_kg_positivo"),
    )


# ── 3b. Procesamiento a harina ────────────────────────────────────────────────

class RegistroProcesamiento(Base):
    """
    Transformación de biomasa fresca a harina de lombriz.
    Registra el rendimiento (kg harina / kg biomasa entrada).
    Fuente: VALENZUELA-QUINONEZ.pdf, Ars pharm 2003_44(1)43-58.pdf (Literatura/)
    """
    __tablename__ = "registro_procesamiento_harina"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    biomasa_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("registro_biomasa.id"), nullable=False
    )
    usuario_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("usuarios.id"), nullable=False
    )

    fecha_procesamiento: Mapped[date] = mapped_column(Date, nullable=False)
    kg_biomasa_entrada: Mapped[float] = mapped_column(
        Numeric(10, 2), nullable=False
    )
    kg_harina_salida: Mapped[float] = mapped_column(
        Numeric(10, 2), nullable=False,
        comment="Kg de harina de lombriz producida (humedad < 12%)"
    )
    rendimiento_pct: Mapped[float | None] = mapped_column(
        Numeric(5, 2), nullable=True,
        comment="CALCULADO: (kg_harina / kg_biomasa) * 100"
    )
    proteina_pct: Mapped[float | None] = mapped_column(
        Numeric(5, 2), nullable=True,
        comment="% de proteína cruda (si se analiza). Eisenia fetida ≈ 60-70%"
    )
    lote_codigo: Mapped[str | None] = mapped_column(String(50), nullable=True)
    observaciones: Mapped[str | None] = mapped_column(Text, nullable=True)

    fecha_registro: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False
    )

    biomasa_origen: Mapped["RegistroBiomasa"] = relationship(
        "RegistroBiomasa", back_populates="procesamiento"
    )

    __table_args__ = (
        Index("idx_procesamiento_fecha", "fecha_procesamiento"),
        CheckConstraint(
            "kg_harina_salida <= kg_biomasa_entrada",
            name="chk_harina_no_supera_biomasa"
        ),
    )


# ── Inventario consolidado ────────────────────────────────────────────────────

class ProductoInventario(str, enum.Enum):
    humus = "humus"
    lixiviado = "lixiviado"
    biomasa_fresca = "biomasa_fresca"
    harina_lombriz = "harina_lombriz"


class Inventario(Base):
    """
    Inventario disponible para venta, por producto.
    Se actualiza automáticamente cuando se registra producción o venta.
    """
    __tablename__ = "inventario"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    producto: Mapped[ProductoInventario] = mapped_column(
        Enum(ProductoInventario), nullable=False
    )
    unidad_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("unidades.id"), nullable=True,
        comment="NULL = inventario consolidado de todas las unidades"
    )
    cantidad_disponible: Mapped[float] = mapped_column(
        Numeric(12, 2), nullable=False, default=0,
        comment="Kg para sólidos, litros para lixiviado"
    )
    unidad_medida: Mapped[str] = mapped_column(
        String(10), nullable=False, default="kg",
        comment="kg o litros"
    )
    precio_unitario_actual: Mapped[float | None] = mapped_column(
        Numeric(10, 2), nullable=True,
        comment="Precio sugerido de venta en bolívares"
    )
    fecha_actualizacion: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now(), nullable=False
    )

    __table_args__ = (
        Index("idx_inventario_producto", "producto"),
        CheckConstraint("cantidad_disponible >= 0", name="chk_inventario_no_negativo"),
    )

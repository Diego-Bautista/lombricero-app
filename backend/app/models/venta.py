"""
Modelos de Venta y Trazabilidad (M4).
Una Venta tiene N líneas, cada una con trazabilidad completa:
unidad origen → lote → comprador.
"""
import enum
from datetime import date, datetime
from sqlalchemy import (
    Integer, String, Boolean, Enum, DateTime, Date,
    Numeric, Text, ForeignKey, func, Index, CheckConstraint
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base
from app.models.produccion import ProductoInventario


class EstadoVenta(str, enum.Enum):
    pendiente = "pendiente"
    completada = "completada"
    cancelada = "cancelada"


class Venta(Base):
    """
    Cabecera de venta. El comprador puede ser un usuario registrado
    o solo nombre + teléfono para ventas informales.
    """
    __tablename__ = "ventas"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Comprador (usuario registrado o contacto informal)
    comprador_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("usuarios.id"), nullable=True,
        comment="FK a usuarios si el comprador tiene cuenta"
    )
    comprador_nombre: Mapped[str] = mapped_column(
        String(150), nullable=False,
        comment="Nombre del comprador (siempre requerido)"
    )
    comprador_telefono: Mapped[str | None] = mapped_column(
        String(15), nullable=True
    )

    # Quién registra la venta
    vendedor_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("usuarios.id"), nullable=False
    )

    fecha_venta: Mapped[date] = mapped_column(Date, nullable=False)
    total_bs: Mapped[float] = mapped_column(
        Numeric(14, 2), nullable=False, default=0,
        comment="CALCULADO: suma de líneas"
    )
    estado: Mapped[EstadoVenta] = mapped_column(
        Enum(EstadoVenta), nullable=False, default=EstadoVenta.completada
    )
    notas: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Para el comprobante PDF
    numero_comprobante: Mapped[str | None] = mapped_column(
        String(30), unique=True, nullable=True,
        comment="Ej: COMP-2025-00142"
    )

    fecha_registro: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False
    )

    lineas: Mapped[list["LineaVenta"]] = relationship(
        "LineaVenta", back_populates="venta", cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index("idx_ventas_fecha", "fecha_venta"),
        Index("idx_ventas_comprador", "comprador_id"),
    )


class LineaVenta(Base):
    """
    Una línea de venta con trazabilidad completa a lote y unidad de origen.
    """
    __tablename__ = "lineas_venta"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    venta_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("ventas.id"), nullable=False
    )

    # Qué se vendió
    producto: Mapped[ProductoInventario] = mapped_column(
        Enum(ProductoInventario), nullable=False
    )
    cantidad: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    unidad_medida: Mapped[str] = mapped_column(
        String(10), nullable=False, default="kg"
    )
    precio_unitario_bs: Mapped[float] = mapped_column(
        Numeric(10, 2), nullable=False
    )
    subtotal_bs: Mapped[float] = mapped_column(
        Numeric(14, 2), nullable=False,
        comment="CALCULADO: cantidad * precio_unitario_bs"
    )

    # Trazabilidad
    lote_codigo: Mapped[str | None] = mapped_column(
        String(50), nullable=True,
        comment="Código del lote de producción de origen"
    )
    unidad_origen_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("unidades.id"), nullable=True,
        comment="Unidad de lombricultura donde se produjo"
    )

    venta: Mapped["Venta"] = relationship("Venta", back_populates="lineas")

    __table_args__ = (
        Index("idx_lineas_venta_id", "venta_id"),
        Index("idx_lineas_producto", "producto"),
        CheckConstraint("cantidad > 0", name="chk_linea_cantidad_positiva"),
        CheckConstraint("precio_unitario_bs >= 0", name="chk_linea_precio_no_negativo"),
    )

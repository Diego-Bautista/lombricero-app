"""
Modelo de Unidad (contenedor de lombricultura urbana descentralizada).
Una Unidad es un contenedor físico en un punto de la ciudad.
Reemplaza la lógica de 'sistemas_vermicompostaje' para el modelo descentralizado.
"""
import enum
from datetime import date, datetime
from sqlalchemy import (
    Integer, String, Boolean, Enum, DateTime, Date,
    Numeric, Text, ForeignKey, func, Index
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base


class TipoPunto(str, enum.Enum):
    mercado = "mercado"
    restaurante = "restaurante"
    residencial = "residencial"
    escuela = "escuela"
    empresa = "empresa"
    otro = "otro"


class EstadoUnidad(str, enum.Enum):
    activa = "activa"
    inactiva = "inactiva"
    mantenimiento = "mantenimiento"
    cosechando = "cosechando"


class SemaforoActividad(str, enum.Enum):
    verde = "verde"       # reporte en < 48h
    amarillo = "amarillo" # 2-4 días sin reporte
    rojo = "rojo"         # 5+ días sin reporte


class Unidad(Base):
    __tablename__ = "unidades"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Identificación
    codigo: Mapped[str] = mapped_column(
        String(30), unique=True, nullable=False,
        comment="Ej: UND-001, UND-EG-042"
    )
    nombre_punto: Mapped[str] = mapped_column(
        String(150), nullable=False,
        comment="Ej: Mercado Municipal El Guayabo"
    )
    tipo_punto: Mapped[TipoPunto] = mapped_column(
        Enum(TipoPunto), nullable=False, default=TipoPunto.otro
    )

    # Ubicación
    direccion: Mapped[str | None] = mapped_column(String(300), nullable=True)
    latitud: Mapped[float | None] = mapped_column(
        Numeric(10, 7), nullable=True,
        comment="GPS — puede ser NULL si no hay smartphone con GPS"
    )
    longitud: Mapped[float | None] = mapped_column(Numeric(10, 7), nullable=True)
    parroquia: Mapped[str | None] = mapped_column(String(100), nullable=True)
    municipio: Mapped[str | None] = mapped_column(String(100), nullable=True)
    estado_ve: Mapped[str | None] = mapped_column(
        String(100), nullable=True,
        comment="Estado venezolano (ej: Yaracuy)"
    )

    # Dimensiones del contenedor
    ancho_m: Mapped[float | None] = mapped_column(Numeric(6, 2), nullable=True)
    largo_m: Mapped[float | None] = mapped_column(Numeric(6, 2), nullable=True)
    alto_m: Mapped[float | None] = mapped_column(Numeric(6, 2), nullable=True)
    volumen_m3: Mapped[float | None] = mapped_column(
        Numeric(8, 3), nullable=True,
        comment="Calculado o ingresado manualmente"
    )

    # Información de inicio
    fecha_instalacion: Mapped[date | None] = mapped_column(Date, nullable=True)
    especie_lombriz_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("especies_lombriz.id"), nullable=True
    )
    estado: Mapped[EstadoUnidad] = mapped_column(
        Enum(EstadoUnidad), nullable=False, default=EstadoUnidad.activa
    )

    # Responsable (FK a usuario con rol productor)
    responsable_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("usuarios.id"), nullable=True
    )

    # Semáforo de actividad (calculado por Celery, cacheado aquí)
    semaforo: Mapped[SemaforoActividad] = mapped_column(
        Enum(SemaforoActividad),
        nullable=False,
        default=SemaforoActividad.rojo,
        comment="Calculado automáticamente según días desde último reporte"
    )
    dias_sin_reporte: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0
    )
    fecha_ultimo_reporte: Mapped[datetime | None] = mapped_column(
        DateTime, nullable=True
    )

    # Metadatos
    observaciones: Mapped[str | None] = mapped_column(Text, nullable=True)
    fecha_creacion: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False
    )
    fecha_modificacion: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now(), nullable=False
    )

    # Relaciones
    responsable: Mapped["Usuario | None"] = relationship(
        "Usuario", back_populates="unidades_responsable",
        foreign_keys=[responsable_id]
    )
    especie_lombriz: Mapped["EspecieLombriz | None"] = relationship("EspecieLombriz")
    reportes: Mapped[list["ReporteChat"]] = relationship(
        "ReporteChat", back_populates="unidad"
    )
    cosechas_humus: Mapped[list["RegistroCosecha"]] = relationship(
        "RegistroCosecha", back_populates="unidad"
    )
    registros_lixiviado: Mapped[list["RegistroLixiviado"]] = relationship(
        "RegistroLixiviado", back_populates="unidad"
    )
    registros_biomasa: Mapped[list["RegistroBiomasa"]] = relationship(
        "RegistroBiomasa", back_populates="unidad"
    )
    visitas: Mapped[list["VisitaTecnica"]] = relationship(
        "VisitaTecnica", back_populates="unidad"
    )
    alertas: Mapped[list["AlertaGenerada"]] = relationship(
        "AlertaGenerada", back_populates="unidad"
    )

    __table_args__ = (
        Index("idx_unidades_codigo", "codigo"),
        Index("idx_unidades_estado", "estado"),
        Index("idx_unidades_semaforo", "semaforo"),
        Index("idx_unidades_responsable", "responsable_id"),
    )

    def __repr__(self) -> str:
        return f"<Unidad id={self.id} codigo={self.codigo} semaforo={self.semaforo}>"

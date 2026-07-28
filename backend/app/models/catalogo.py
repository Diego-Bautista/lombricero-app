"""
Catálogos maestros y configuración del sistema.
EspecieLombriz, Material orgánico, ConfiguracionSistema.
"""
from datetime import datetime
from sqlalchemy import (
    Integer, String, Boolean, DateTime,
    Numeric, Text, func, Index, UniqueConstraint
)
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base


class EspecieLombriz(Base):
    """
    Catálogo de especies de lombrices.
    Especie principal: Eisenia fetida (Lombriz Roja Californiana).
    Fuente: Edwards & Arancon (2022) Biology and Ecology of Earthworms.
    """
    __tablename__ = "especies_lombriz"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nombre_cientifico: Mapped[str] = mapped_column(
        String(100), nullable=False, unique=True
    )
    nombre_comun: Mapped[str | None] = mapped_column(String(100), nullable=True)
    temperatura_optima_min_c: Mapped[float | None] = mapped_column(
        Numeric(4, 1), nullable=True,
        comment="°C. Eisenia fetida: 15°C"
    )
    temperatura_optima_max_c: Mapped[float | None] = mapped_column(
        Numeric(4, 1), nullable=True,
        comment="°C. Eisenia fetida: 25°C"
    )
    temperatura_critica_max_c: Mapped[float | None] = mapped_column(
        Numeric(4, 1), nullable=True,
        comment="°C por encima de la cual hay mortalidad. Eisenia fetida: 35°C"
    )
    ph_optimo_min: Mapped[float | None] = mapped_column(
        Numeric(3, 1), nullable=True,
        comment="Eisenia fetida: 6.5"
    )
    ph_optimo_max: Mapped[float | None] = mapped_column(
        Numeric(3, 1), nullable=True,
        comment="Eisenia fetida: 7.5"
    )
    descripcion: Mapped[str | None] = mapped_column(Text, nullable=True)
    activo: Mapped[bool] = mapped_column(Boolean, default=True)
    fecha_creacion: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now()
    )


class Material(Base):
    """
    Catálogo de materiales orgánicos para alimentación.
    Datos de composición basados en:
    Edwards et al. (2010) Vermiculture Technology, Tabla 2.1
    """
    __tablename__ = "materiales"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nombre: Mapped[str] = mapped_column(String(100), nullable=False)
    tipo: Mapped[str] = mapped_column(
        String(20), nullable=False,
        comment="nitrogeno | carbono | mixto | compost"
    )
    porcentaje_nitrogeno: Mapped[float | None] = mapped_column(Numeric(5, 2))
    porcentaje_carbono: Mapped[float | None] = mapped_column(Numeric(5, 2))
    ratio_cn: Mapped[float | None] = mapped_column(
        Numeric(6, 2), nullable=True,
        comment="Relación C:N. Óptimo para vermicompostaje: 25-35"
    )
    densidad_kg_m3: Mapped[float | None] = mapped_column(Numeric(6, 2))
    descripcion: Mapped[str | None] = mapped_column(Text)
    activo: Mapped[bool] = mapped_column(Boolean, default=True)
    fecha_creacion: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now()
    )

    __table_args__ = (
        Index("idx_materiales_tipo", "tipo"),
    )


class ConfiguracionSistema(Base):
    """
    Parámetros configurables por el admin.
    Clave-valor tipado. Incluye el factor de CO₂.
    """
    __tablename__ = "configuracion_sistema"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    clave: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    valor: Mapped[str] = mapped_column(Text, nullable=False)
    tipo: Mapped[str] = mapped_column(
        String(20), nullable=False, default="string",
        comment="string | float | int | bool | json"
    )
    descripcion: Mapped[str] = mapped_column(String(300), nullable=False)
    modificado_por: Mapped[int | None] = mapped_column(
        Integer, nullable=True
    )
    fecha_modificacion: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )

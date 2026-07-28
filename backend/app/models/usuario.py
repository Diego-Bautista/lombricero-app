"""
Modelo de Usuario.
Autenticación: teléfono venezolano + PIN de 6 dígitos. SIN email.
4 roles: admin, tecnico, productor, comprador.
"""
import enum
from datetime import datetime
from sqlalchemy import (
    Integer, String, Boolean, Enum, DateTime,
    func, Index
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base


class RolUsuario(str, enum.Enum):
    admin = "admin"
    tecnico = "tecnico"
    productor = "productor"
    comprador = "comprador"


class Usuario(Base):
    __tablename__ = "usuarios"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Identificación — SIN email
    nombre: Mapped[str] = mapped_column(String(100), nullable=False)
    telefono: Mapped[str] = mapped_column(
        String(15), unique=True, nullable=False,
        comment="Teléfono venezolano normalizado (04XX1234567)"
    )
    pin_hash: Mapped[str] = mapped_column(
        String(255), nullable=False,
        comment="PIN de 6 dígitos hasheado con bcrypt"
    )

    # Rol y estado
    rol: Mapped[RolUsuario] = mapped_column(
        Enum(RolUsuario), nullable=False, default=RolUsuario.productor
    )
    activo: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Metadatos
    fecha_creacion: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False
    )
    ultima_conexion: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    # Refresh token almacenado para invalidación
    refresh_token_hash: Mapped[str | None] = mapped_column(
        String(255), nullable=True,
        comment="Hash del último refresh token emitido"
    )

    # Relaciones
    unidades_responsable: Mapped[list["Unidad"]] = relationship(
        "Unidad", back_populates="responsable", foreign_keys="Unidad.responsable_id"
    )
    reportes: Mapped[list["ReporteChat"]] = relationship(
        "ReporteChat", back_populates="usuario"
    )
    visitas_realizadas: Mapped[list["VisitaTecnica"]] = relationship(
        "VisitaTecnica", back_populates="tecnico"
    )

    __table_args__ = (
        Index("idx_usuarios_telefono", "telefono"),
        Index("idx_usuarios_rol_activo", "rol", "activo"),
    )

    def __repr__(self) -> str:
        return f"<Usuario id={self.id} telefono={self.telefono} rol={self.rol}>"

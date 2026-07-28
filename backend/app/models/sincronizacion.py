"""
Cola de sincronización offline.
Recibe batches de registros del frontend (IndexedDB) y los procesa.
"""
import enum
from datetime import datetime
from sqlalchemy import (
    Integer, String, Enum, DateTime, Text, JSON,
    ForeignKey, func, Index
)
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base


class EstadoSync(str, enum.Enum):
    pendiente = "pendiente"
    procesado = "procesado"
    error = "error"
    duplicado = "duplicado"     # uuid_cliente ya existe en DB


class ColaSincronizacion(Base):
    """
    Registro de sincronización offline.
    El frontend envía un batch de UUIDs que aún no están en el servidor.
    """
    __tablename__ = "cola_sincronizacion"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    uuid_registro: Mapped[str] = mapped_column(
        String(36), unique=True, nullable=False,
        comment="UUID del registro en IndexedDB del cliente"
    )
    tabla_destino: Mapped[str] = mapped_column(
        String(60), nullable=False,
        comment="Ej: reportes_chat, registro_cosecha_humus"
    )
    operacion: Mapped[str] = mapped_column(
        String(10), nullable=False, default="INSERT",
        comment="INSERT | UPDATE | DELETE"
    )
    datos_json: Mapped[dict] = mapped_column(
        JSON, nullable=False,
        comment="Payload completo del registro a insertar/actualizar"
    )

    usuario_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("usuarios.id"), nullable=False
    )
    dispositivo_id: Mapped[str | None] = mapped_column(
        String(100), nullable=True,
        comment="Identificador del dispositivo (User-Agent + fingerprint)"
    )

    estado: Mapped[EstadoSync] = mapped_column(
        Enum(EstadoSync), nullable=False, default=EstadoSync.pendiente
    )
    intentos: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    error_mensaje: Mapped[str | None] = mapped_column(Text, nullable=True)

    fecha_recibido: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False
    )
    fecha_procesado: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    __table_args__ = (
        Index("idx_sync_estado", "estado"),
        Index("idx_sync_uuid", "uuid_registro"),
        Index("idx_sync_usuario", "usuario_id"),
    )

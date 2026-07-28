"""
Endpoints de autenticación.
Login: teléfono venezolano + PIN de 6 dígitos. SIN email.
Admin genera PINs iniciales y los distribuye.
"""
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel, field_validator

from app.core.database import get_db
from app.core.security import (
    verificar_pin, crear_access_token, crear_refresh_token,
    decodificar_token, normalizar_telefono, es_telefono_valido,
    es_pin_valido, hash_pin,
)
from app.models.usuario import Usuario, RolUsuario
from app.api.deps import CurrentUser, DbSession

router = APIRouter(prefix="/auth", tags=["Autenticación"])


# ── Schemas ───────────────────────────────────────────────────────────────────

class LoginRequest(BaseModel):
    telefono: str
    pin: str

    @field_validator("telefono")
    @classmethod
    def validar_telefono(cls, v: str) -> str:
        normalizado = normalizar_telefono(v)
        if not es_telefono_valido(normalizado):
            raise ValueError("Teléfono venezolano inválido. Formato: 04XX-XXXXXXX")
        return normalizado

    @field_validator("pin")
    @classmethod
    def validar_pin(cls, v: str) -> str:
        if not es_pin_valido(v):
            raise ValueError("El PIN debe tener exactamente 6 dígitos numéricos")
        return v


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    usuario_id: int
    nombre: str
    rol: str


class RefreshRequest(BaseModel):
    refresh_token: str


class CambiarPinRequest(BaseModel):
    pin_actual: str
    pin_nuevo: str

    @field_validator("pin_nuevo")
    @classmethod
    def validar_pin_nuevo(cls, v: str) -> str:
        if not es_pin_valido(v):
            raise ValueError("El PIN debe tener exactamente 6 dígitos numéricos")
        return v


# ── Endpoints ─────────────────────────────────────────────────────────────────

@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Iniciar sesión con teléfono venezolano y PIN",
)
def login(request: LoginRequest, db: Session = Depends(get_db)):
    """
    Autenticación con número de teléfono venezolano + PIN de 6 dígitos.
    El admin genera y distribuye el PIN inicial.
    Retorna JWT de acceso (30 días) + refresh token (90 días).
    """
    usuario = db.query(Usuario).filter(
        Usuario.telefono == request.telefono,
        Usuario.activo == True,  # noqa: E712
    ).first()

    if not usuario or not verificar_pin(request.pin, usuario.pin_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Teléfono o PIN incorrecto.",
        )

    # Actualizar última conexión
    usuario.ultima_conexion = datetime.now(timezone.utc)
    db.commit()

    token_data = {"sub": str(usuario.id), "rol": usuario.rol.value}
    access_token = crear_access_token(token_data)
    refresh_token = crear_refresh_token(token_data)

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        usuario_id=usuario.id,
        nombre=usuario.nombre,
        rol=usuario.rol.value,
    )


@router.post(
    "/refresh",
    response_model=TokenResponse,
    summary="Renovar access token con refresh token",
)
def refresh_token(request: RefreshRequest, db: Session = Depends(get_db)):
    """
    Renueva el access token usando el refresh token.
    Crítico para sesiones largas en entornos con conectividad intermitente.
    """
    payload = decodificar_token(request.refresh_token)
    if payload is None or payload.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token inválido o expirado. Inicia sesión nuevamente.",
        )

    usuario_id = payload.get("sub")
    usuario = db.query(Usuario).filter(
        Usuario.id == int(usuario_id),
        Usuario.activo == True,  # noqa: E712
    ).first()

    if not usuario:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuario no encontrado.",
        )

    token_data = {"sub": str(usuario.id), "rol": usuario.rol.value}
    new_access = crear_access_token(token_data)
    new_refresh = crear_refresh_token(token_data)

    return TokenResponse(
        access_token=new_access,
        refresh_token=new_refresh,
        usuario_id=usuario.id,
        nombre=usuario.nombre,
        rol=usuario.rol.value,
    )


@router.post(
    "/cambiar-pin",
    summary="Cambiar el PIN del usuario autenticado",
)
def cambiar_pin(
    request: CambiarPinRequest,
    usuario: CurrentUser,
    db: DbSession,
):
    """Permite al usuario cambiar su propio PIN."""
    if not verificar_pin(request.pin_actual, usuario.pin_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El PIN actual no es correcto.",
        )

    usuario.pin_hash = hash_pin(request.pin_nuevo)
    db.commit()

    return {"mensaje": "PIN actualizado correctamente."}


@router.get(
    "/yo",
    summary="Obtener datos del usuario autenticado",
)
def obtener_perfil(usuario: CurrentUser):
    """Retorna los datos básicos del usuario autenticado."""
    return {
        "id": usuario.id,
        "nombre": usuario.nombre,
        "telefono": usuario.telefono,
        "rol": usuario.rol.value,
        "ultima_conexion": usuario.ultima_conexion,
    }

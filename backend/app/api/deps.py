"""
Dependencias compartidas de FastAPI.
get_current_user: extrae y valida el JWT, retorna el usuario activo.
require_rol: verifica que el usuario tenga el rol necesario.
"""
from typing import Annotated
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import decodificar_token
from app.models.usuario import Usuario, RolUsuario

security = HTTPBearer()


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(security)],
    db: Session = Depends(get_db),
) -> Usuario:
    """
    Extrae el usuario del JWT Bearer token.
    Lanza 401 si el token es inválido o el usuario está inactivo.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="No autenticado. Verifica tu sesión.",
        headers={"WWW-Authenticate": "Bearer"},
    )

    payload = decodificar_token(credentials.credentials)
    if payload is None:
        raise credentials_exception

    if payload.get("type") != "access":
        raise credentials_exception

    usuario_id: int | None = payload.get("sub")
    if usuario_id is None:
        raise credentials_exception

    usuario = db.query(Usuario).filter(
        Usuario.id == int(usuario_id),
        Usuario.activo == True,  # noqa: E712
    ).first()

    if usuario is None:
        raise credentials_exception

    return usuario


def require_rol(*roles: RolUsuario):
    """
    Dependencia factory: verifica que el usuario tenga uno de los roles dados.
    Uso: Depends(require_rol(RolUsuario.admin, RolUsuario.tecnico))
    """
    def _check(usuario: Usuario = Depends(get_current_user)) -> Usuario:
        if usuario.rol not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"No tienes permiso para esta acción. Rol requerido: {[r.value for r in roles]}",
            )
        return usuario
    return _check


# Tipos anotados de uso frecuente
CurrentUser = Annotated[Usuario, Depends(get_current_user)]
AdminUser = Annotated[Usuario, Depends(require_rol(RolUsuario.admin))]
TecnicoOAdmin = Annotated[Usuario, Depends(require_rol(RolUsuario.admin, RolUsuario.tecnico))]
DbSession = Annotated[Session, Depends(get_db)]

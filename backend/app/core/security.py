"""
Módulo de seguridad: hashing de PIN, JWT, validación de teléfonos venezolanos.
Sin email en ningún flujo — el identificador es teléfono venezolano + PIN de 6 dígitos.
"""
from datetime import datetime, timedelta, timezone
from typing import Optional
import re

from jose import jwt, JWTError
from passlib.context import CryptContext

from app.core.config import settings


# ── Hashing de PIN ────────────────────────────────────────────────────────────
# bcrypt es suficiente para PINs de 6 dígitos con rounds=12
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_pin(pin: str) -> str:
    """Hashea un PIN de 6 dígitos con bcrypt."""
    return pwd_context.hash(pin)


def verificar_pin(pin: str, pin_hash: str) -> bool:
    """Verifica un PIN contra su hash."""
    return pwd_context.verify(pin, pin_hash)


# ── Validación de teléfono venezolano ─────────────────────────────────────────
# Formatos válidos: 04XX-XXXXXXX, 0212-XXXXXXX, +58-4XX-XXXXXXX
PATRON_TELEFONO_VE = re.compile(
    r"^(\+58|0058)?[\s-]?(0?4[12467][0-9]|0?2[0-9]{2})[\s-]?[0-9]{3}[\s-]?[0-9]{4}$"
)


def normalizar_telefono(telefono: str) -> str:
    """
    Normaliza el teléfono a formato 04XX1234567 (sin espacios ni guiones).
    Ejemplo: '+58 412-123-4567' → '04121234567'
    """
    # Eliminar todo excepto dígitos y el signo +
    solo_digitos = re.sub(r"[^\d]", "", telefono)
    # Convertir +5804XX... a 04XX...
    if solo_digitos.startswith("58") and len(solo_digitos) == 12:
        solo_digitos = "0" + solo_digitos[2:]
    return solo_digitos


def es_telefono_valido(telefono: str) -> bool:
    """Valida que el teléfono sea venezolano válido."""
    normalizado = normalizar_telefono(telefono)
    # Teléfono venezolano normalizado: 11 dígitos empezando con 0
    return bool(re.match(r"^0(4[12467][0-9]|2[0-9]{2})\d{7}$", normalizado))


def es_pin_valido(pin: str) -> bool:
    """Valida que el PIN sea exactamente 6 dígitos numéricos."""
    return bool(re.match(r"^\d{6}$", pin))


# ── JWT ───────────────────────────────────────────────────────────────────────
def crear_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Crea un JWT de acceso con expiración configurable."""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(
            minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
        )
    to_encode.update({"exp": expire, "type": "access"})
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def crear_refresh_token(data: dict) -> str:
    """Crea un JWT de refresh de larga duración."""
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(
        days=settings.REFRESH_TOKEN_EXPIRE_DAYS
    )
    to_encode.update({"exp": expire, "type": "refresh"})
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def decodificar_token(token: str) -> Optional[dict]:
    """
    Decodifica y valida un JWT.
    Retorna el payload o None si el token es inválido/expirado.
    """
    try:
        payload = jwt.decode(
            token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM]
        )
        return payload
    except JWTError:
        return None

"""
M2 — Gestión de Participantes y creación de usuarios.

Un Participante es un usuario con rol=productor que tiene datos
adicionales del proyecto (cédula, dirección, técnico asignado).

Flujo de alta de nuevo participante:
  1. Admin/Técnico crea el usuario (genera PIN inicial)
  2. Se crea automáticamente su ficha de Participante
  3. Admin entrega el PIN de forma física (no hay email)
"""
from datetime import date, datetime
from typing import Optional
import secrets
import string

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, Field

from app.api.deps import AdminUser, TecnicoOAdmin, CurrentUser, DbSession
from app.core.security import (
    hash_pin, es_telefono_valido, normalizar_telefono, es_pin_valido
)
from app.models.usuario import Usuario, RolUsuario
from app.models.participante import Participante
from app.models.unidad import Unidad

router = APIRouter(prefix="/participantes", tags=["M2 — Participantes"])


# ── Helpers ───────────────────────────────────────────────────────────────────

def _generar_pin_inicial() -> str:
    """
    Genera un PIN de 6 dígitos aleatorio para el alta inicial.
    El participante DEBE cambiarlo en su primer login.
    """
    return "".join(secrets.choice(string.digits) for _ in range(6))


# ── Schemas ───────────────────────────────────────────────────────────────────

class ParticipanteCrear(BaseModel):
    """
    Crea un usuario con rol=productor + ficha de participante.
    El PIN inicial es generado por el sistema; admin lo entrega físicamente.
    """
    # Datos de usuario (autenticación)
    nombre: str = Field(..., min_length=2, max_length=150)
    telefono: str = Field(
        ...,
        examples=["04140123456", "04240123456"],
        description="Número venezolano formato 04XX-XXXXXXX (sin guiones ni +58)"
    )
    pin_inicial: Optional[str] = Field(
        None,
        description="PIN de 6 dígitos. Si se omite, se genera automáticamente."
    )

    # Datos del participante
    cedula: Optional[str] = Field(None, examples=["V-12345678"])
    direccion_hogar: Optional[str] = None
    parroquia: Optional[str] = None
    municipio: Optional[str] = None
    fecha_ingreso: Optional[date] = None
    tecnico_asignado_id: Optional[int] = None
    notas_tecnico: Optional[str] = None


class UsuarioCrear(BaseModel):
    """
    Crea cualquier tipo de usuario (admin, técnico, comprador).
    No crea ficha de participante.
    """
    nombre: str = Field(..., min_length=2, max_length=150)
    telefono: str
    rol: RolUsuario
    pin_inicial: Optional[str] = None


class ParticipanteActualizar(BaseModel):
    cedula: Optional[str] = None
    direccion_hogar: Optional[str] = None
    parroquia: Optional[str] = None
    municipio: Optional[str] = None
    fecha_ingreso: Optional[date] = None
    activo_proyecto: Optional[bool] = None
    tecnico_asignado_id: Optional[int] = None
    notas_tecnico: Optional[str] = None


class UsuarioResumen(BaseModel):
    id: int
    nombre: str
    telefono: str
    rol: RolUsuario
    activo: bool
    ultima_conexion: Optional[datetime]
    fecha_creacion: datetime

    model_config = {"from_attributes": True}


class ParticipanteDetalle(BaseModel):
    id: int
    usuario_id: int
    nombre: str
    telefono: str
    cedula: Optional[str]
    direccion_hogar: Optional[str]
    parroquia: Optional[str]
    municipio: Optional[str]
    fecha_ingreso: Optional[date]
    activo_proyecto: bool
    tecnico_asignado_id: Optional[int]
    tecnico_nombre: Optional[str] = None
    notas_tecnico: Optional[str]
    fecha_creacion: datetime
    unidades: list[dict] = []

    model_config = {"from_attributes": True}


class RespuestaCreacionUsuario(BaseModel):
    """Incluye el PIN inicial para que el admin lo entregue físicamente."""
    usuario: UsuarioResumen
    pin_inicial: str
    mensaje: str = (
        "⚠️ Entrega este PIN al participante de forma personal y segura. "
        "El sistema no lo almacena en texto plano. "
        "El participante DEBE cambiarlo en su primer acceso."
    )


# ── Endpoints: Usuarios (admin only) ─────────────────────────────────────────

@router.get("/usuarios", response_model=list[UsuarioResumen])
def listar_usuarios(
    db: DbSession,
    _: TecnicoOAdmin,
    rol: Optional[RolUsuario] = None,
    activo: Optional[bool] = None,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
):
    """Lista todos los usuarios del sistema. Técnico/Admin."""
    q = db.query(Usuario)
    if rol:
        q = q.filter(Usuario.rol == rol)
    if activo is not None:
        q = q.filter(Usuario.activo == activo)
    return q.order_by(Usuario.nombre).offset(offset).limit(limit).all()


@router.post("/usuarios", response_model=RespuestaCreacionUsuario, status_code=201)
def crear_usuario(
    datos: UsuarioCrear,
    db: DbSession,
    _: AdminUser,
):
    """
    Crea cualquier tipo de usuario.
    Requiere rol admin.
    Retorna el PIN inicial en texto plano (solo esta vez — entregarlo manualmente).
    """
    telefono = normalizar_telefono(datos.telefono)
    if not es_telefono_valido(telefono):
        raise HTTPException(
            status_code=422,
            detail="Teléfono inválido. Formato venezolano requerido: 04XX-XXXXXXX"
        )

    if db.query(Usuario).filter(Usuario.telefono == telefono).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Ya existe un usuario con el teléfono {telefono}."
        )

    pin = datos.pin_inicial or _generar_pin_inicial()
    if not es_pin_valido(pin):
        raise HTTPException(
            status_code=422,
            detail="El PIN debe tener exactamente 6 dígitos numéricos."
        )

    usuario = Usuario(
        nombre=datos.nombre,
        telefono=telefono,
        pin_hash=hash_pin(pin),
        rol=datos.rol,
        activo=True,
    )
    db.add(usuario)
    db.commit()
    db.refresh(usuario)

    return RespuestaCreacionUsuario(
        usuario=UsuarioResumen.model_validate(usuario),
        pin_inicial=pin,
    )


@router.patch("/usuarios/{usuario_id}/estado", status_code=200)
def cambiar_estado_usuario(
    usuario_id: int,
    activo: bool,
    db: DbSession,
    admin: AdminUser,
):
    """
    Activa o desactiva un usuario.
    No se puede desactivar a sí mismo.
    """
    if usuario_id == admin.id:
        raise HTTPException(
            status_code=400,
            detail="No puedes desactivarte a ti mismo."
        )

    usuario = db.query(Usuario).filter(Usuario.id == usuario_id).first()
    if not usuario:
        raise HTTPException(status_code=404, detail="Usuario no encontrado.")

    usuario.activo = activo
    db.commit()
    return {"mensaje": f"Usuario {'activado' if activo else 'desactivado'} correctamente."}


@router.post("/usuarios/{usuario_id}/reset-pin", response_model=RespuestaCreacionUsuario)
def reset_pin_usuario(
    usuario_id: int,
    db: DbSession,
    _: AdminUser,
):
    """
    Admin resetea el PIN de cualquier usuario y retorna el nuevo PIN inicial.
    Usar cuando un participante olvida su PIN.
    """
    usuario = db.query(Usuario).filter(Usuario.id == usuario_id).first()
    if not usuario:
        raise HTTPException(status_code=404, detail="Usuario no encontrado.")

    nuevo_pin = _generar_pin_inicial()
    usuario.pin_hash = hash_pin(nuevo_pin)
    usuario.refresh_token_hash = None  # invalidar sesión activa
    db.commit()
    db.refresh(usuario)

    return RespuestaCreacionUsuario(
        usuario=UsuarioResumen.model_validate(usuario),
        pin_inicial=nuevo_pin,
        mensaje=(
            "⚠️ PIN reseteado. Entrega el nuevo PIN al usuario de forma personal. "
            "El sistema no lo almacena en texto plano."
        )
    )


# ── Endpoints: Participantes ──────────────────────────────────────────────────

@router.get("/", response_model=list[ParticipanteDetalle])
def listar_participantes(
    db: DbSession,
    usuario: TecnicoOAdmin,
    activo: Optional[bool] = None,
    tecnico_id: Optional[int] = None,
    municipio: Optional[str] = None,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
):
    """
    Lista participantes (productores) con su ficha de proyecto.
    Técnico/Admin. Técnico puede filtrar por sus propios asignados.
    """
    from sqlalchemy.orm import selectinload
    q = (
        db.query(Participante)
        .join(Usuario, Participante.usuario_id == Usuario.id)
        .options(selectinload(Participante.usuario))
    )

    if activo is not None:
        q = q.filter(Participante.activo_proyecto == activo)
    if tecnico_id:
        q = q.filter(Participante.tecnico_asignado_id == tecnico_id)
    if municipio:
        q = q.filter(Participante.municipio.ilike(f"%{municipio}%"))

    participantes = q.order_by(Usuario.nombre).offset(offset).limit(limit).all()

    resultado = []
    for p in participantes:
        tecnico = None
        if p.tecnico_asignado_id:
            tecnico = db.query(Usuario).filter(
                Usuario.id == p.tecnico_asignado_id
            ).first()

        unidades = db.query(Unidad).filter(
            Unidad.responsable_id == p.usuario_id
        ).all()

        resultado.append(ParticipanteDetalle(
            id=p.id,
            usuario_id=p.usuario_id,
            nombre=p.usuario.nombre,
            telefono=p.usuario.telefono,
            cedula=p.cedula,
            direccion_hogar=p.direccion_hogar,
            parroquia=p.parroquia,
            municipio=p.municipio,
            fecha_ingreso=p.fecha_ingreso,
            activo_proyecto=p.activo_proyecto,
            tecnico_asignado_id=p.tecnico_asignado_id,
            tecnico_nombre=tecnico.nombre if tecnico else None,
            notas_tecnico=p.notas_tecnico,
            fecha_creacion=p.fecha_creacion,
            unidades=[
                {"id": u.id, "codigo": u.codigo, "nombre_punto": u.nombre_punto,
                 "semaforo": u.semaforo.value}
                for u in unidades
            ],
        ))

    return resultado


@router.post("/", response_model=dict, status_code=201)
def crear_participante(
    datos: ParticipanteCrear,
    db: DbSession,
    _: TecnicoOAdmin,
):
    """
    Crea un usuario productor + ficha de participante en un solo paso.
    Retorna el PIN inicial para entregarlo manualmente.
    """
    telefono = normalizar_telefono(datos.telefono)
    if not es_telefono_valido(telefono):
        raise HTTPException(
            status_code=422,
            detail="Teléfono inválido. Formato venezolano: 04XX-XXXXXXX"
        )

    if db.query(Usuario).filter(Usuario.telefono == telefono).first():
        raise HTTPException(
            status_code=409,
            detail=f"Ya existe un usuario con el teléfono {telefono}."
        )

    pin = datos.pin_inicial or _generar_pin_inicial()
    if not es_pin_valido(pin):
        raise HTTPException(
            status_code=422,
            detail="El PIN debe tener exactamente 6 dígitos numéricos."
        )

    # Crear usuario
    usuario = Usuario(
        nombre=datos.nombre,
        telefono=telefono,
        pin_hash=hash_pin(pin),
        rol=RolUsuario.productor,
        activo=True,
    )
    db.add(usuario)
    db.flush()  # obtener usuario.id antes del commit

    # Crear ficha de participante
    participante = Participante(
        usuario_id=usuario.id,
        cedula=datos.cedula,
        direccion_hogar=datos.direccion_hogar,
        parroquia=datos.parroquia,
        municipio=datos.municipio,
        fecha_ingreso=datos.fecha_ingreso or date.today(),
        activo_proyecto=True,
        tecnico_asignado_id=datos.tecnico_asignado_id,
        notas_tecnico=datos.notas_tecnico,
    )
    db.add(participante)
    db.commit()

    return {
        "usuario_id": usuario.id,
        "nombre": usuario.nombre,
        "telefono": usuario.telefono,
        "pin_inicial": pin,
        "mensaje": (
            "✅ Participante creado. "
            "⚠️ Entrega el PIN al participante de forma PERSONAL Y SEGURA. "
            "No lo envíes por canales digitales. "
            "El participante debe cambiarlo en su primer acceso."
        )
    }


@router.get("/{participante_id}", response_model=ParticipanteDetalle)
def obtener_participante(
    participante_id: int,
    db: DbSession,
    usuario: CurrentUser,
):
    """
    Detalle de un participante.
    Un productor solo puede ver su propia ficha.
    """
    from sqlalchemy.orm import selectinload

    p = (
        db.query(Participante)
        .options(selectinload(Participante.usuario))
        .filter(Participante.id == participante_id)
        .first()
    )
    if not p:
        raise HTTPException(status_code=404, detail="Participante no encontrado.")

    # Restricción: productor solo ve su propio perfil
    if usuario.rol == RolUsuario.productor and p.usuario_id != usuario.id:
        raise HTTPException(status_code=403, detail="Acceso denegado.")

    tecnico = None
    if p.tecnico_asignado_id:
        tecnico = db.query(Usuario).filter(Usuario.id == p.tecnico_asignado_id).first()

    unidades = db.query(Unidad).filter(Unidad.responsable_id == p.usuario_id).all()

    return ParticipanteDetalle(
        id=p.id,
        usuario_id=p.usuario_id,
        nombre=p.usuario.nombre,
        telefono=p.usuario.telefono,
        cedula=p.cedula,
        direccion_hogar=p.direccion_hogar,
        parroquia=p.parroquia,
        municipio=p.municipio,
        fecha_ingreso=p.fecha_ingreso,
        activo_proyecto=p.activo_proyecto,
        tecnico_asignado_id=p.tecnico_asignado_id,
        tecnico_nombre=tecnico.nombre if tecnico else None,
        notas_tecnico=p.notas_tecnico,
        fecha_creacion=p.fecha_creacion,
        unidades=[
            {"id": u.id, "codigo": u.codigo, "nombre_punto": u.nombre_punto,
             "semaforo": u.semaforo.value}
            for u in unidades
        ],
    )


@router.patch("/{participante_id}", response_model=ParticipanteDetalle)
def actualizar_participante(
    participante_id: int,
    datos: ParticipanteActualizar,
    db: DbSession,
    usuario: CurrentUser,
):
    """
    Actualiza la ficha de un participante.

    - **Técnico/Admin**: pueden actualizar todos los campos incluyendo notas y técnico asignado.
    - **Productor**: solo puede actualizar sus propios datos de contacto.
    """
    from sqlalchemy.orm import selectinload

    p = (
        db.query(Participante)
        .options(selectinload(Participante.usuario))
        .filter(Participante.id == participante_id)
        .first()
    )
    if not p:
        raise HTTPException(status_code=404, detail="Participante no encontrado.")

    # Restricción por rol
    if usuario.rol == RolUsuario.productor:
        if p.usuario_id != usuario.id:
            raise HTTPException(status_code=403, detail="Acceso denegado.")
        # Productor solo puede actualizar datos personales
        campos_permitidos = {"cedula", "direccion_hogar", "parroquia", "municipio"}
        for campo, valor in datos.model_dump(exclude_unset=True).items():
            if campo in campos_permitidos:
                setattr(p, campo, valor)
    else:
        # Técnico/Admin: todos los campos
        for campo, valor in datos.model_dump(exclude_unset=True).items():
            setattr(p, campo, valor)

    db.commit()
    db.refresh(p)

    # Recargar con relaciones para la respuesta
    return obtener_participante(participante_id, db, usuario)

"""
Inicialización completa de la base de datos para Lombricero.
Crea todas las tablas y el usuario admin desde cero.
Funciona con SQLite (desarrollo) y MySQL (producción).

Uso (con .venv activo):
    python inicializar_db.py
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

print("=" * 60)
print("  🪱  Lombricero — Inicialización de base de datos")
print("=" * 60)

from app.core.config import settings
from app.core.database import engine, Base
from app.core.security import hash_pin
import app.models  # registra todos los modelos en Base.metadata  # noqa: F401

print(f"\n  DB: {settings.DATABASE_URL[:70]}")

# ── 1. Crear todas las tablas ─────────────────────────────────────────────────
print("\n[ 1/4 ] Creando tablas...")
try:
    Base.metadata.create_all(bind=engine)
    tablas = list(Base.metadata.tables.keys())
    print(f"        ✓ {len(tablas)} tablas: {', '.join(tablas)}")
except Exception as e:
    print(f"        ✗ Error: {e}")
    sys.exit(1)

from sqlalchemy.orm import Session
from app.models.usuario import Usuario, RolUsuario
from app.models.catalogo import EspecieLombriz, Material, ConfiguracionSistema
from app.models.alerta import ReglaAlerta
from app.models.gamificacion import Insignia

# ── 2. Usuario admin (primero, porque ReglaAlerta tiene FK a usuarios.id) ─────
print("\n[ 2/4 ] Creando usuario administrador...")
ADMIN_TELEFONO = "04140000000"
ADMIN_PIN      = "123456"

with Session(engine) as db:
    if not db.query(Usuario).filter(Usuario.telefono == ADMIN_TELEFONO).first():
        db.add(Usuario(
            nombre="Administrador Lombricero",
            telefono=ADMIN_TELEFONO,
            pin_hash=hash_pin(ADMIN_PIN),
            rol=RolUsuario.admin,
            activo=True,
        ))
        db.commit()
        print(f"        ✓ Admin creado (tel: {ADMIN_TELEFONO})")
    else:
        print(f"        ℹ  Ya existe")

# ── 3. Datos del catálogo ─────────────────────────────────────────────────────
print("\n[ 3/4 ] Insertando datos del catálogo...")
with Session(engine) as db:

    if db.query(EspecieLombriz).count() == 0:
        db.add_all([
            EspecieLombriz(nombre_cientifico="Eisenia fetida",    nombre_comun="Lombriz Roja Californiana", temperatura_optima_min_c=15, temperatura_optima_max_c=25, temperatura_critica_max_c=35, ph_optimo_min=6.5, ph_optimo_max=7.5, descripcion="Especie principal del proyecto. Alta tasa reproductiva."),
            EspecieLombriz(nombre_cientifico="Eisenia andrei",    nombre_comun="Lombriz Roja Tigre",        temperatura_optima_min_c=15, temperatura_optima_max_c=25, temperatura_critica_max_c=35, ph_optimo_min=6.5, ph_optimo_max=7.5, descripcion="Similar a E. fetida, pigmentacion uniforme."),
            EspecieLombriz(nombre_cientifico="Lumbricus rubellus",nombre_comun="Lombriz Roja",              temperatura_optima_min_c=10, temperatura_optima_max_c=20, temperatura_critica_max_c=28, ph_optimo_min=6.0, ph_optimo_max=7.5, descripcion="Adaptable a climas mas frios."),
        ])
        print("        ✓ Especies de lombriz")

    if db.query(Material).count() == 0:
        db.add_all([
            Material(nombre="Estircol de caballo",        tipo="nitrogeno", porcentaje_nitrogeno=2.3, porcentaje_carbono=25.0, ratio_cn=10.9,  densidad_kg_m3=600, descripcion="Rico en nitrogeno."),
            Material(nombre="Estircol de vaca",           tipo="nitrogeno", porcentaje_nitrogeno=2.0, porcentaje_carbono=20.0, ratio_cn=10.0,  densidad_kg_m3=650, descripcion="Buena humedad natural."),
            Material(nombre="Residuos de cocina",         tipo="nitrogeno", porcentaje_nitrogeno=2.5, porcentaje_carbono=35.0, ratio_cn=14.0,  densidad_kg_m3=400, descripcion="Disponible en mercados."),
            Material(nombre="Raquis de palma",            tipo="carbono",   porcentaje_nitrogeno=0.8, porcentaje_carbono=45.0, ratio_cn=56.3,  densidad_kg_m3=300, descripcion="Subproducto de Yaracuy."),
            Material(nombre="Hojas secas",                tipo="carbono",   porcentaje_nitrogeno=0.7, porcentaje_carbono=55.0, ratio_cn=78.6,  densidad_kg_m3=200, descripcion="Alto C:N."),
            Material(nombre="Carton sin tintas",          tipo="carbono",   porcentaje_nitrogeno=0.3, porcentaje_carbono=65.0, ratio_cn=216.7, densidad_kg_m3=150, descripcion="Humedecer antes de usar."),
            Material(nombre="Compost termofilico",        tipo="compost",   porcentaje_nitrogeno=1.5, porcentaje_carbono=30.0, ratio_cn=20.0,  densidad_kg_m3=500, descripcion="Listo para lombrices."),
        ])
        print("        ✓ Materiales organicos")

    if db.query(ConfiguracionSistema).count() == 0:
        db.add_all([
            ConfiguracionSistema(clave="factor_co2_kg_por_kg_residuo", valor="0.43",   tipo="float",  descripcion="Factor CO2eq (IPCC 2006)"),
            ConfiguracionSistema(clave="alerta_dias_amarillo",          valor="2",      tipo="int",    descripcion="Dias sin reporte -> amarillo"),
            ConfiguracionSistema(clave="alerta_dias_rojo",              valor="5",      tipo="int",    descripcion="Dias sin reporte -> rojo"),
            ConfiguracionSistema(clave="alerta_dias_notificacion",      valor="4",      tipo="int",    descripcion="Dias sin reporte -> notificar tecnico"),
            ConfiguracionSistema(clave="nombre_proyecto",               valor="Lombricero - El Guayabo, Yaracuy", tipo="string", descripcion="Nombre del proyecto"),
            ConfiguracionSistema(clave="version_app",                   valor="1.0.0", tipo="string", descripcion="Version actual"),
        ])
        print("        ✓ Configuracion del sistema")

    if db.query(ReglaAlerta).count() == 0:
        db.add_all([
            ReglaAlerta(tipo="sin_reporte_amarillo",    nivel="advertencia", activa=True, parametros={"umbral_dias": 4},    descripcion="Unidad 4+ dias sin reporte",         notificar_tecnico=True,  notificar_admin=False, creado_por=1),
            ReglaAlerta(tipo="humedad_seca_consecutiva",nivel="advertencia", activa=True, parametros={"n_consecutivos": 2}, descripcion="Humedad seca 2+ dias seguidos",      notificar_tecnico=True,  notificar_admin=False, creado_por=1),
            ReglaAlerta(tipo="olor_critico",            nivel="critica",     activa=True, parametros={},                    descripcion="Olor a putrefaccion detectado",       notificar_tecnico=True,  notificar_admin=True,  creado_por=1),
            ReglaAlerta(tipo="ia_estado_critico",       nivel="critica",     activa=True, parametros={},                    descripcion="IA detecta estado critico en foto",   notificar_tecnico=True,  notificar_admin=True,  creado_por=1),
        ])
        print("        ✓ Reglas de alerta")

    if db.query(Insignia).count() == 0:
        db.add_all([
            Insignia(tipo="primer_reporte",           nombre="Primer paso",      descripcion="Enviaste tu primer reporte",              icono="🌱"),
            Insignia(tipo="semana_perfecta",          nombre="Semana perfecta",  descripcion="7 dias seguidos reportando",              icono="⭐"),
            Insignia(tipo="mes_activo",               nombre="Un mes activo",    descripcion="30 dias participando",                    icono="🏅"),
            Insignia(tipo="tres_meses_activo",        nombre="Constancia total", descripcion="3 meses activo",                          icono="🏆"),
            Insignia(tipo="primera_cosecha_humus",    nombre="Primera cosecha",  descripcion="Primera cosecha de humus",                icono="🌍"),
            Insignia(tipo="primera_cosecha_lixiviado",nombre="Primer lixiviado", descripcion="Recolectaste tu primer lixiviado",        icono="💧"),
            Insignia(tipo="primera_biomasa",          nombre="Primera biomasa",  descripcion="Cosechaste tu primera biomasa",           icono="🪱"),
            Insignia(tipo="cosecha_10kg",             nombre="10 kg producidos", descripcion="Mas de 10 kg de humus",                   icono="💪"),
            Insignia(tipo="cosecha_100kg",            nombre="100 kg producidos",descripcion="Mas de 100 kg de humus",                  icono="🌟"),
            Insignia(tipo="primer_mes_ranking_top3",  nombre="Top 3 del mes",    descripcion="Top 3 del ranking mensual",               icono="🥉"),
            Insignia(tipo="embajador",                nombre="Embajador",        descripcion="Reconocimiento especial por dedicacion",  icono="🦸"),
        ])
        print("        ✓ Insignias / gamificacion")

    db.commit()

# ── 4. Marcar migración como aplicada ─────────────────────────────────────────
print("\n[ 4/4 ] Marcando migracion como aplicada...")
try:
    from sqlalchemy import text
    with engine.connect() as conn:
        conn.execute(text("CREATE TABLE IF NOT EXISTS alembic_version (version_num VARCHAR(32) NOT NULL)"))
        if not conn.execute(text("SELECT version_num FROM alembic_version")).fetchone():
            conn.execute(text("INSERT INTO alembic_version VALUES ('001_schema_inicial')"))
        conn.commit()
    print("        ✓ alembic_version actualizado")
except Exception:
    pass

print()
print("=" * 60)
print("  ✅  Base de datos lista.")
print()
print("  Credenciales de acceso a la app:")
print(f"      Teléfono : {ADMIN_TELEFONO}")
print(f"      PIN      : {ADMIN_PIN}")
print()
print("  Siguiente paso:")
print("      uvicorn app.main:app --reload --port 8000")
print("=" * 60)

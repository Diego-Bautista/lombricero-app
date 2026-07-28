"""
Script de configuración inicial de Lombricero.
Ejecutar UNA SOLA VEZ desde la carpeta backend con el .venv activo:

    python setup_inicial.py

Hace:
  1. Verifica la conexión a MySQL
  2. Crea la base de datos si no existe
  3. Aplica las migraciones (alembic upgrade head)
  4. Crea el usuario administrador inicial
"""
import sys
import subprocess
import re

# ── 1. Leer DATABASE_URL desde .env ───────────────────────────────────────────
def leer_env(ruta=".env"):
    valores = {}
    try:
        with open(ruta, encoding="utf-8") as f:
            for linea in f:
                linea = linea.strip()
                if linea and not linea.startswith("#") and "=" in linea:
                    clave, _, valor = linea.partition("=")
                    valores[clave.strip()] = valor.strip()
    except FileNotFoundError:
        print("✗ No se encontró el archivo .env — cópialo desde .env.example")
        sys.exit(1)
    return valores

env = leer_env()
DATABASE_URL = env.get("DATABASE_URL", "")

# Parsear componentes de la URL
# mysql+pymysql://user:pass@host:port/dbname
m = re.match(
    r"mysql\+pymysql://([^:]+):([^@]*)@([^:/]+):?(\d*)/(\w+)",
    DATABASE_URL
)
if not m:
    print(f"✗ DATABASE_URL no reconocida: {DATABASE_URL}")
    sys.exit(1)

DB_USER, DB_PASS, DB_HOST, DB_PORT, DB_NAME = m.groups()
DB_PORT = int(DB_PORT) if DB_PORT else 3306

print("=" * 60)
print("  🪱  Lombricero — Configuración inicial")
print("=" * 60)
print(f"  Host:     {DB_HOST}:{DB_PORT}")
print(f"  Base de datos: {DB_NAME}")
print(f"  Usuario MySQL: {DB_USER}")
print()

# ── 2. Importar pymysql para crear la DB si no existe ────────────────────────
try:
    import pymysql
except ImportError:
    print("✗ pymysql no está instalado. Activa el .venv y ejecuta: pip install -r requirements.txt")
    sys.exit(1)

print("[ 1/4 ] Verificando conexión a MySQL...")
try:
    conn = pymysql.connect(
        host=DB_HOST, port=DB_PORT,
        user=DB_USER, password=DB_PASS,
        connect_timeout=5,
    )
    print(f"        ✓ Conectado como '{DB_USER}'")
except pymysql.err.OperationalError as e:
    print(f"        ✗ Error de conexión: {e}")
    print()
    print("  ¿Qué hacer?")
    print("  • Verifica que MySQL esté corriendo")
    print("  • Verifica usuario/contraseña en el .env")
    print(f"  • Si el usuario no existe, crea el usuario y la DB en MySQL:")
    print(f"      CREATE USER '{DB_USER}'@'localhost' IDENTIFIED BY '{DB_PASS}';")
    print(f"      CREATE DATABASE {DB_NAME} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;")
    print(f"      GRANT ALL PRIVILEGES ON {DB_NAME}.* TO '{DB_USER}'@'localhost';")
    print(f"      FLUSH PRIVILEGES;")
    sys.exit(1)

print(f"[ 2/4 ] Creando base de datos '{DB_NAME}' si no existe...")
with conn.cursor() as cur:
    cur.execute(
        f"CREATE DATABASE IF NOT EXISTS `{DB_NAME}` "
        f"CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
    )
conn.close()
print(f"        ✓ Base de datos '{DB_NAME}' lista")

# ── 3. Migraciones ────────────────────────────────────────────────────────────
print("[ 3/4 ] Aplicando migraciones (alembic upgrade head)...")
result = subprocess.run(
    [sys.executable, "-m", "alembic", "upgrade", "head"],
    capture_output=True, text=True
)
if result.returncode != 0:
    print("        ✗ Error en alembic:")
    print(result.stderr)
    sys.exit(1)
print("        ✓ Migraciones aplicadas")

# ── 4. Crear usuario admin inicial ────────────────────────────────────────────
print("[ 4/4 ] Creando usuario administrador inicial...")

# Importar modelos ya con la DB lista
from app.core.database import SessionLocal
from app.core.security import hash_pin
from app.models.usuario import Usuario, RolUsuario

ADMIN_TELEFONO = "04121234567"   # ← cámbialo si quieres
ADMIN_PIN      = "123456"        # ← cámbialo después desde la app
ADMIN_NOMBRE   = "Administrador"

db = SessionLocal()
try:
    existente = db.query(Usuario).filter(Usuario.telefono == ADMIN_TELEFONO).first()
    if existente:
        print(f"        ℹ  Ya existe el usuario con teléfono {ADMIN_TELEFONO} — no se creó de nuevo")
    else:
        admin = Usuario(
            nombre=ADMIN_NOMBRE,
            telefono=ADMIN_TELEFONO,
            pin_hash=hash_pin(ADMIN_PIN),
            rol=RolUsuario.admin,
            activo=True,
        )
        db.add(admin)
        db.commit()
        print(f"        ✓ Usuario admin creado")
finally:
    db.close()

print()
print("=" * 60)
print("  ✅  ¡Todo listo! Credenciales para entrar a la app:")
print()
print(f"      Teléfono : {ADMIN_TELEFONO}")
print(f"      PIN      : {ADMIN_PIN}")
print()
print("  ⚠️  Cambia el PIN desde Perfil → Cambiar PIN una vez dentro.")
print("=" * 60)

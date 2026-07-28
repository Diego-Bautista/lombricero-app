"""
Punto de entrada principal de la API FastAPI — Lombricero.app
"""
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.staticfiles import StaticFiles

from app.core.config import settings
from app.api import auth, reportes, dashboard
from app.api import unidades, participantes, tecnico
from app.api import catalogo, ia
from app.api.produccion import router as produccion_router, router_ventas
from app.api import intenciones_micro, registros_cama_micro

# Asegurar que el directorio de uploads existe
UPLOAD_DIR = Path("uploads/fotos")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Eventos de inicio y apagado.
    Al iniciar: verificar conectividad a DB.
    """
    from app.core.database import engine
    from sqlalchemy import text
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        print("✓ Conexión a MySQL establecida")
    except Exception as e:
        print(f"✗ Error de conexión a MySQL: {e}")
    yield
    print("✓ Lombricero API apagada correctamente")


app = FastAPI(
    title="Lombricero API",
    description=(
        "Sistema de gestión de lombricultura urbana descentralizada.\n\n"
        "**Empresa B de economía circular** — Parroquia El Guayabo, Yaracuy, Venezuela.\n\n"
        "### Módulos\n"
        "| Módulo | Descripción | Prefijo |\n"
        "|--------|-------------|--------|\n"
        "| **M1** | Chat wizard de reporte (offline-first) | `/api/v1/reportes` |\n"
        "| **M2** | Unidades y participantes | `/api/v1/unidades` · `/api/v1/participantes` |\n"
        "| **M3** | Monitoreo técnico y alertas | `/api/v1/tecnico` |\n"
        "| **M4** | Producción y comercialización | `/api/v1/produccion` · `/api/v1/ventas` |\n"
        "| **M5** | Dashboard de triple impacto | `/api/v1/dashboard` |\n"
        "| **M6** | Reconocimiento visual (Claude Vision) | `/api/v1/ia` |\n\n"
        "### Autenticación\n"
        "Todos los endpoints (excepto `/dashboard/publico`) requieren JWT Bearer token.\n"
        "Obtener token: `POST /api/v1/auth/login` con `telefono` + `pin`.\n\n"
        "### Roles\n"
        "- `admin`: acceso total\n"
        "- `tecnico`: gestión y monitoreo\n"
        "- `productor`: sus propias unidades y reportes\n"
        "- `comprador`: solo consulta de inventario y catálogo"
    ),
    version="1.0.0",
    docs_url="/docs" if settings.DEBUG else None,
    redoc_url="/redoc" if settings.DEBUG else None,
    lifespan=lifespan,
)

# ── Middleware ─────────────────────────────────────────────────────────────────
# CORS — crítico para la PWA
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.get_allowed_origins(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# GZip — reduce tamaño de respuestas para conexiones lentas venezolanas
app.add_middleware(GZipMiddleware, minimum_size=1000)

# ── Archivos estáticos (fotos subidas) ────────────────────────────────────────
# En producción, servir desde nginx o S3. Esto es para desarrollo.
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

# ── Routers ────────────────────────────────────────────────────────────────────
V1 = "/api/v1"

# Auth
app.include_router(auth.router, prefix=V1)

# M1 — Reportes
app.include_router(reportes.router, prefix=V1)

# M2 — Unidades y participantes
app.include_router(unidades.router, prefix=V1)
app.include_router(participantes.router, prefix=V1)

# M3 — Monitoreo técnico
app.include_router(tecnico.router, prefix=V1)

# M4 — Producción y ventas
app.include_router(produccion_router, prefix=V1)
app.include_router(router_ventas, prefix=V1)

# M5 — Dashboard
app.include_router(dashboard.router, prefix=V1)

# M6 — IA / Visión
app.include_router(ia.router, prefix=V1)

# Catálogos (especies, materiales, config)
app.include_router(catalogo.router, prefix=V1)

# Microproductor — intenciones de venta/compra (público)
app.include_router(intenciones_micro.router, prefix="/api/micro")

# Microproductor — registros de datos de cama (público)
app.include_router(registros_cama_micro.router, prefix="/api/micro")


# ── Endpoints de sistema ───────────────────────────────────────────────────────

@app.get("/", tags=["Sistema"], include_in_schema=False)
def raiz():
    """Healthcheck básico — no incluido en el esquema OpenAPI."""
    return {
        "mensaje": "Lombricero API activa 🪱",
        "version": "1.0.0",
        "docs": "/docs",
    }


@app.get("/api/v1/health", tags=["Sistema"])
def health():
    """
    Healthcheck con estado de la DB para monitoreo externo.
    No requiere autenticación.
    """
    from app.core.database import engine
    from sqlalchemy import text
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        db_ok = True
    except Exception:
        db_ok = False

    return {
        "estado": "ok" if db_ok else "degradado",
        "db": "conectada" if db_ok else "desconectada",
        "version": "1.0.0",
        "modulos": ["M1", "M2", "M3", "M4", "M5", "M6"],
    }

"""
Exportación centralizada de todos los modelos SQLAlchemy.
Alembic los descubre desde aquí vía app.core.database.Base.
"""
from app.models.usuario import Usuario
from app.models.unidad import Unidad
from app.models.participante import Participante
from app.models.reporte import ReporteChat, ResultadoIA
from app.models.produccion import (
    RegistroCosecha,
    RegistroLixiviado,
    RegistroBiomasa,
    RegistroProcesamiento,
    Inventario,
)
from app.models.venta import Venta, LineaVenta
from app.models.visita import VisitaTecnica
from app.models.alerta import ReglaAlerta, AlertaGenerada
from app.models.gamificacion import Insignia, LogroParticipante, RankingCache
from app.models.sincronizacion import ColaSincronizacion
from app.models.catalogo import EspecieLombriz, Material, ConfiguracionSistema

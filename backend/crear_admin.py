import sys
sys.path.insert(0, ".")
from app.core.database import engine
from app.core.security import hash_pin
from app.models.usuario import Usuario, RolUsuario
from app.models.catalogo import EspecieLombriz, Material, ConfiguracionSistema
from app.models.alerta import ReglaAlerta
from app.models.gamificacion import Insignia
from app.models.unidad import Unidad, TipoPunto, EstadoUnidad, SemaforoActividad
from sqlalchemy.orm import Session

TELEFONO = "04140000000"
PIN      = "123456"

with Session(engine) as db:
    # Admin
    if not db.query(Usuario).filter(Usuario.telefono == TELEFONO).first():
        db.add(Usuario(
            nombre="Administrador Lombricero",
            telefono=TELEFONO,
            pin_hash=hash_pin(PIN),
            rol=RolUsuario.admin,
            activo=True,
        ))
        db.commit()
        print("Admin creado OK")
    else:
        print("Admin ya existe")

    # Catalogo basico
    if db.query(EspecieLombriz).count() == 0:
        db.add_all([
            EspecieLombriz(nombre_cientifico="Eisenia fetida", nombre_comun="Lombriz Roja Californiana",
                           temperatura_optima_min_c=15, temperatura_optima_max_c=25,
                           temperatura_critica_max_c=35, ph_optimo_min=6.5, ph_optimo_max=7.5,
                           descripcion="Especie principal del proyecto."),
        ])
        print("Especies OK")

    if db.query(ConfiguracionSistema).count() == 0:
        db.add_all([
            ConfiguracionSistema(clave="factor_co2_kg_por_kg_residuo", valor="0.43",   tipo="float",  descripcion="Factor CO2eq IPCC 2006"),
            ConfiguracionSistema(clave="alerta_dias_amarillo",          valor="2",      tipo="int",    descripcion="Dias sin reporte -> amarillo"),
            ConfiguracionSistema(clave="alerta_dias_rojo",              valor="5",      tipo="int",    descripcion="Dias sin reporte -> rojo"),
        ])
        print("Configuracion OK")

    if db.query(ReglaAlerta).count() == 0:
        db.add_all([
            ReglaAlerta(tipo="sin_reporte_amarillo",    nivel="advertencia", activa=True, parametros={"umbral_dias": 4},    descripcion="Unidad 4+ dias sin reporte",   notificar_tecnico=True, notificar_admin=False, creado_por=1),
            ReglaAlerta(tipo="olor_critico",            nivel="critica",     activa=True, parametros={},                    descripcion="Olor a putrefaccion detectado", notificar_tecnico=True, notificar_admin=True,  creado_por=1),
        ])
        print("Reglas alerta OK")

    if db.query(Insignia).count() == 0:
        db.add_all([
            Insignia(tipo="primer_reporte", nombre="Primer paso",    descripcion="Enviaste tu primer reporte", icono="Semilla"),
            Insignia(tipo="semana_perfecta",nombre="Semana perfecta",descripcion="7 dias seguidos",            icono="Estrella"),
            Insignia(tipo="mes_activo",     nombre="Un mes activo",  descripcion="30 dias participando",       icono="Medalla"),
            Insignia(tipo="tres_meses_activo",      nombre="Constancia",     descripcion="3 meses activo",             icono="Trofeo"),
            Insignia(tipo="primera_cosecha_humus",  nombre="Primera cosecha",descripcion="Primera cosecha humus",       icono="Tierra"),
            Insignia(tipo="primera_cosecha_lixiviado", nombre="Primer lixiviado", descripcion="Primer lixiviado",      icono="Gota"),
            Insignia(tipo="primera_biomasa",        nombre="Primera biomasa",descripcion="Primera biomasa",             icono="Lombriz"),
            Insignia(tipo="cosecha_10kg",           nombre="10 kg",          descripcion="Mas de 10 kg humus",         icono="Bicep"),
            Insignia(tipo="cosecha_100kg",          nombre="100 kg",         descripcion="Mas de 100 kg humus",        icono="Estrella2"),
            Insignia(tipo="primer_mes_ranking_top3",nombre="Top 3",          descripcion="Top 3 ranking mensual",      icono="Bronce"),
            Insignia(tipo="embajador",              nombre="Embajador",      descripcion="Reconocimiento especial",    icono="Heroe"),
        ])
        print("Insignias OK")

    # Unidad de ejemplo
    if db.query(Unidad).count() == 0:
        admin = db.query(Usuario).filter(Usuario.telefono == TELEFONO).first()
        db.add(Unidad(
            codigo="UND-001",
            nombre_punto="Unidad Central El Guayabo",
            tipo_punto=TipoPunto.residencial,
            direccion="Parroquia El Guayabo, Yaracuy",
            parroquia="El Guayabo",
            municipio="Nirgua",
            estado_ve="Yaracuy",
            estado=EstadoUnidad.activa,
            semaforo=SemaforoActividad.verde,
            dias_sin_reporte=0,
            responsable_id=admin.id if admin else None,
        ))
        print("Unidad de ejemplo creada: UND-001")
    else:
        print("Unidades ya existen (" + str(db.query(Unidad).count()) + " unidades)")

    db.commit()

print()
print("Base de datos lista.")
print("Telefono: " + TELEFONO)
print("PIN     : " + PIN)

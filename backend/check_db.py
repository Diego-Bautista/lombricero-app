import sys
sys.path.insert(0, ".")
from app.core.database import engine
from sqlalchemy import text

with engine.connect() as c:
    usuarios = c.execute(text("SELECT nombre, telefono, rol FROM usuarios")).fetchall()
    tablas   = c.execute(text("SELECT count(*) FROM sqlite_master WHERE type='table'")).scalar()

print(f"Tablas en DB : {tablas}")
print(f"Usuarios     : {usuarios}")

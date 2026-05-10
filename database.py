from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import urllib

SERVIDOR   = "localhost"           # o "NOMBRE_PC\\SQLEXPRESS"
BASE_DATOS = "inventario_abarrotes"
USUARIO    = "aldair"
CONTRASENA = "python123"

params = urllib.parse.quote_plus(
    f"DRIVER={{ODBC Driver 17 for SQL Server}};"
    f"SERVER={SERVIDOR};DATABASE={BASE_DATOS};"
    f"UID={USUARIO};PWD={CONTRASENA};"
    "TrustServerCertificate=yes;"
)

engine = create_engine(
    f"mssql+pyodbc:///?odbc_connect={params}",
    fast_executemany=True,
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
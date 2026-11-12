import yaml
import urllib.parse
import logging
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)
logger = logging.getLogger("ETL_AW")

def load_config(config_path: str = "config.yml") -> dict:
    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)

def get_engine(config: dict, section: str) -> Engine:
    db_conf = config[section]
    engine_type = db_conf.get("engine", "mssql").lower()
    
    if engine_type in ["mssql", "sqlserver"]:
        driver = db_conf.get("driver", "ODBC Driver 18 for SQL Server")
        server = db_conf.get("host", "localhost")
        port = db_conf.get("port")
        if port and port != 1433 and "," not in server:
            server = f"{server},{port}"
        database = db_conf["dbname"]
        trusted = db_conf.get("trusted_connection", True)
        
        if trusted:
            conn_str = (
                f"DRIVER={{{driver}}};"
                f"SERVER={server};"
                f"DATABASE={database};"
                f"Trusted_Connection=yes;"
                f"TrustServerCertificate=yes;"
            )
        else:
            user = db_conf.get("user", "")
            password = db_conf.get("password", "")
            conn_str = (
                f"DRIVER={{{driver}}};"
                f"SERVER={server};"
                f"DATABASE={database};"
                f"UID={user};"
                f"PWD={password};"
                f"TrustServerCertificate=yes;"
            )
            
        params = urllib.parse.quote_plus(conn_str)
        logger.info(f"Conectando a SQL Server [{database}] en {server}...")
        return create_engine(f"mssql+pyodbc:///?odbc_connect={params}", fast_executemany=True)
    else:
        # Conexión a PostgreSQL (por si se usa en el futuro)
        driver = db_conf.get("drivername", "postgresql+psycopg2")
        user = db_conf["user"]
        password = db_conf["password"]
        host = db_conf["host"]
        port = db_conf["port"]
        dbname = db_conf["dbname"]
        
        url = f"{driver}://{user}:{password}@{host}:{port}/{dbname}"
        logger.info(f"Conectando a PostgreSQL [{dbname}] en {host}:{port}...")
        return create_engine(url, pool_pre_ping=True)

def init_dwh_schema(dwh_engine: Engine, sql_file_path: str = "sql/01_create_schema.sql"):
    logger.info("Verificando existencia de tablas del DWH en SQL Server...")
    with dwh_engine.connect() as conn:
        count = conn.execute(text("SELECT COUNT(*) FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_TYPE = 'BASE TABLE'")).scalar()
        if count >= 15:
            logger.info(f"Esquema DWH verificado ({count} tablas ya existen en AdventureWorks_DW).")
            return
            
    with open(sql_file_path, "r", encoding="utf-8") as f:
        full_sql = f.read()
        
    raw_conn = dwh_engine.raw_connection()
    try:
        cursor = raw_conn.cursor()
        for batch in full_sql.split("GO"):
            clean_batch = batch.strip()
            if clean_batch:
                cursor.execute(clean_batch)
        raw_conn.commit()
    finally:
        raw_conn.close()
    logger.info("Esquema DWH inicializado.")

import yaml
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
    driver = db_conf.get("drivername", "postgresql+psycopg2")
    user = db_conf["user"]
    password = db_conf["password"]
    host = db_conf["host"]
    port = db_conf["port"]
    dbname = db_conf["dbname"]
    
    url = f"{driver}://{user}:{password}@{host}:{port}/{dbname}"
    return create_engine(url, pool_pre_ping=True)

def init_dwh_schema(dwh_engine: Engine, sql_file_path: str = "sql/01_create_schema.sql"):
    logger.info("Verificando / Inicializando esquema DWH en PostgreSQL...")
    with open(sql_file_path, "r", encoding="utf-8") as f:
        ddl = f.read()
    with dwh_engine.begin() as conn:
        conn.execute(text(ddl))
    logger.info("Esquema DWH listo.")

import pandas as pd
from sqlalchemy import inspect
from sqlalchemy.engine import Engine
import logging

logger = logging.getLogger("ETL_AW")

def load_dimension(
    df: pd.DataFrame,
    table_name: str,
    dwh_conn: Engine,
    identity_col: str | None = None,
    chunksize: int = 2000
) -> pd.DataFrame:
    """
    Carga una dimensión en SQL Server filtrando automáticamente las columnas válidas
    y retorna el DataFrame con sus claves subrogadas generadas.
    """
    df_to_load = df.copy()
    if identity_col and identity_col in df_to_load.columns:
        df_to_load = df_to_load.drop(columns=[identity_col])
        
    inspector = inspect(dwh_conn)
    db_columns = [col["name"] for col in inspector.get_columns(table_name)]
    
    # Filtrar solo columnas que realmente existan en la tabla de la base de datos
    valid_cols = [c for c in df_to_load.columns if c in db_columns]
    df_to_load = df_to_load[valid_cols]
    
    logger.info(f"Cargando dimensión [{table_name}] ({len(df_to_load)} registros)...")
    df_to_load.to_sql(
        name=table_name,
        con=dwh_conn,
        if_exists="append",
        index=False,
        chunksize=chunksize
    )
    # Recupera las claves generadas para construir diccionarios de lookup
    df_loaded = pd.read_sql_query(f"SELECT * FROM {table_name};", dwh_conn)
    logger.info(f"Dimensión [{table_name}] cargada exitosamente.")
    return df_loaded

def load_fact(
    df_fact: pd.DataFrame,
    table_name: str,
    target_columns: list[str],
    dwh_conn: Engine,
    chunksize: int = 2000
):
    """
    Inserta registros en una tabla de hechos validando las columnas destino contra la BD.
    """
    inspector = inspect(dwh_conn)
    db_columns = [col["name"] for col in inspector.get_columns(table_name)]
    valid_cols = [c for c in target_columns if c in df_fact.columns and c in db_columns]
    df_to_load = df_fact[valid_cols]
    
    logger.info(f"Cargando tabla de hechos [{table_name}] ({len(df_to_load)} registros)...")
    df_to_load.to_sql(
        name=table_name,
        con=dwh_conn,
        if_exists="append",
        index=False,
        chunksize=chunksize
    )
    logger.info(f"Tabla de hechos [{table_name}] cargada exitosamente.")

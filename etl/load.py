import pandas as pd
from sqlalchemy.engine import Engine
import logging

logger = logging.getLogger("ETL_AW")

def load_dimension(
    df: pd.DataFrame,
    table_name: str,
    dwh_conn: Engine,
    if_exists: str = "append",
    chunksize: int = 5000
) -> pd.DataFrame:
    """
    Carga una dimensión en la bodega de datos y retorna el DataFrame con sus claves generadas.
    """
    logger.info(f"Cargando dimensión '{table_name}' ({len(df)} registros)...")
    df.to_sql(
        name=table_name,
        con=dwh_conn,
        if_exists=if_exists,
        index=False,
        chunksize=chunksize,
        method="multi"
    )
    # Recupera las claves generadas para construir diccionarios de lookup
    df_loaded = pd.read_sql_table(table_name, dwh_conn)
    logger.info(f"Dimensión '{table_name}' cargada exitosamente.")
    return df_loaded

def load_fact(
    df_fact: pd.DataFrame,
    table_name: str,
    target_columns: list[str],
    dwh_conn: Engine,
    chunksize: int = 5000
):
    """
    Inserta registros en una tabla de hechos validando las columnas destino.
    """
    valid_cols = [c for c in target_columns if c in df_fact.columns]
    df_to_load = df_fact[valid_cols]
    logger.info(f"Cargando tabla de hechos '{table_name}' ({len(df_to_load)} registros)...")
    
    df_to_load.to_sql(
        name=table_name,
        con=dwh_conn,
        if_exists="append",
        index=False,
        chunksize=chunksize,
        method="multi"
    )
    logger.info(f"Tabla de hechos '{table_name}' cargada exitosamente.")

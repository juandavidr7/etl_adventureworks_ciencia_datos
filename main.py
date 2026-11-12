import sys
import logging
from etl import utils_etl, extract, transform, load

logger = logging.getLogger("ETL_AW")

def run_pipeline():
    logger.info("==================================================")
    logger.info("Iniciando Pipeline ETL - Data Marts AdventureWorks")
    logger.info("==================================================")
    
    # 1. Cargar configuración y motores de BD
    try:
        config = utils_etl.load_config("config.yml")
    except Exception as e:
        logger.error(f"Error cargando config.yml: {e}")
        sys.exit(1)
        
    try:
        oltp_conn = utils_etl.get_engine(config, "OLTP_SOURCE")
        dwh_conn = utils_etl.get_engine(config, "DWH_TARGET")
    except Exception as e:
        logger.error(f"Error conectando a bases de datos: {e}")
        sys.exit(1)
        
    # 2. Inicializar esquema en PostgreSQL DWH si no existe
    try:
        utils_etl.init_dwh_schema(dwh_conn, "sql/01_create_schema.sql")
    except Exception as e:
        logger.error(f"Error ejecutando DDL: {e}")
        
    settings = config.get("SETTINGS", {})
    lookups = {}
    
    # 3. Flujo de Dimensiones
    if settings.get("LOAD_DIMENSIONS", True):
        logger.info("--- Fase 1: Extracción, Transformación y Carga de Dimensiones ---")
        
        # DimDate
        df_date = transform.transform_date(settings.get("START_DATE", "2011-01-01"), settings.get("END_DATE", "2025-12-31"))
        load.load_dimension(df_date, "dim_date", dwh_conn, if_exists="append")
        
        # DimSalesTerritory
        raw_terr = extract.extract_sales_territories(oltp_conn)
        df_terr = transform.transform_territories(raw_terr)
        lookups["territory"] = load.load_dimension(df_terr, "dim_sales_territory", dwh_conn)
        
        # DimGeography
        raw_geo = extract.extract_geography(oltp_conn)
        df_geo = transform.transform_geography(raw_geo, lookups["territory"])
        load.load_dimension(df_geo, "dim_geography", dwh_conn)
        
        # Jerarquía DimProduct (Snowflake)
        raw_cat, raw_subcat, raw_prod = extract.extract_product_hierarchy(oltp_conn)
        df_cat, df_subcat, df_prod = transform.transform_product_hierarchy(raw_cat, raw_subcat, raw_prod)
        loaded_cat = load.load_dimension(df_cat, "dim_product_category", dwh_conn)
        
        df_subcat = df_subcat.merge(loaded_cat[["category_alternate_key", "product_category_key"]],
                                    on="category_alternate_key", how="left")
        loaded_subcat = load.load_dimension(df_subcat, "dim_product_subcategory", dwh_conn)
        
        df_prod = df_prod.merge(loaded_subcat[["subcategory_alternate_key", "product_subcategory_key"]],
                                left_on="productsubcategoryid", right_on="subcategory_alternate_key", how="left")
        df_prod = df_prod.drop(columns=["productsubcategoryid", "subcategory_alternate_key"], errors="ignore")
        lookups["product"] = load.load_dimension(df_prod, "dim_product", dwh_conn)
        
        # DimPromotion
        raw_prom = extract.extract_promotions(oltp_conn)
        df_prom = transform.transform_promotions(raw_prom)
        lookups["promotion"] = load.load_dimension(df_prom, "dim_promotion", dwh_conn)
        
        # DimCurrency
        raw_curr = extract.extract_currencies(oltp_conn)
        df_curr = transform.transform_currencies(raw_curr)
        lookups["currency"] = load.load_dimension(df_curr, "dim_currency", dwh_conn)
        
        # DimCustomer (Internet Sales)
        raw_cust = extract.extract_customers(oltp_conn)
        df_cust = transform.transform_customers(raw_cust)
        lookups["customer"] = load.load_dimension(df_cust, "dim_customer", dwh_conn)
        
        # DimReseller (Reseller Sales)
        raw_reseller = extract.extract_resellers(oltp_conn)
        df_reseller = transform.transform_resellers(raw_reseller)
        lookups["reseller"] = load.load_dimension(df_reseller, "dim_reseller", dwh_conn)
        
        # DimEmployee (Reseller Sales)
        raw_emp = extract.extract_employees(oltp_conn)
        df_emp = transform.transform_employees(raw_emp)
        lookups["employee"] = load.load_dimension(df_emp, "dim_employee", dwh_conn)
        
        # DimSalesReason
        raw_reasons, _ = extract.extract_sales_reasons(oltp_conn)
        df_reason = raw_reasons.rename(columns={
            "salesreasonid": "sales_reason_alternate_key",
            "name": "sales_reason_name",
            "reasontype": "sales_reason_reason_type"
        })
        lookups["sales_reason"] = load.load_dimension(df_reason, "dim_sales_reason", dwh_conn)
        
        logger.info("Carga de dimensiones completada exitosamente.")
        
    # 4. Flujo de Tablas de Hechos
    if settings.get("LOAD_FACTS", True):
        logger.info("--- Fase 2: Extracción, Transformación y Carga de Hechos ---")
        
        fact_cols = [
            "product_key", "order_date_key", "due_date_key", "ship_date_key",
            "promotion_key", "currency_key", "sales_territory_key",
            "sales_order_number", "sales_order_line_number", "revision_number",
            "order_quantity", "unit_price", "extended_amount", "unit_price_discount_pct",
            "discount_amount", "product_standard_cost", "total_product_cost", "sales_amount",
            "tax_amt", "freight", "carrier_tracking_number", "customer_po_number",
            "order_date", "due_date", "ship_date"
        ]
        
        # 4.1 FactInternetSales (OnlineOrderFlag = 1)
        h_inet, d_inet = extract.extract_sales_orders(oltp_conn, online_flag=1)
        fact_inet = transform.transform_fact_sales(h_inet, d_inet, lookups, is_internet=True)
        inet_cols = fact_cols + ["customer_key"]
        load.load_fact(fact_inet, "fact_internet_sales", inet_cols, dwh_conn)
        
        # 4.2 FactResellerSales (OnlineOrderFlag = 0)
        h_reseller, d_reseller = extract.extract_sales_orders(oltp_conn, online_flag=0)
        fact_reseller = transform.transform_fact_sales(h_reseller, d_reseller, lookups, is_internet=False)
        reseller_cols = fact_cols + ["reseller_key", "employee_key"]
        load.load_fact(fact_reseller, "fact_reseller_sales", reseller_cols, dwh_conn)
        
        logger.info("Carga de hechos completada exitosamente.")
        
    logger.info("==================================================")
    logger.info("Pipeline ETL finalizado con éxito.")
    logger.info("==================================================")

if __name__ == "__main__":
    run_pipeline()

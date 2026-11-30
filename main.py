import sys
import logging
from etl import utils_etl, extract, transform, load

logger = logging.getLogger("ETL_AW")

def run_pipeline():
    logger.info("================================================================")
    logger.info("Iniciando Pipeline ETL - Data Marts AdventureWorks en SQL Server")
    logger.info("================================================================")
    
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
        
    # 2. Inicializar esquema en SQL Server si no existe
    try:
        utils_etl.init_dwh_schema(dwh_conn, "sql/01_create_schema.sql")
    except Exception as e:
        logger.error(f"Error verificando DDL: {e}")
        
    settings = config.get("SETTINGS", {})
    lookups = {}
    
    # 3. Flujo de Carga de Dimensiones
    if settings.get("LOAD_DIMENSIONS", True):
        logger.info("--- Fase 1: Extracción, Transformación y Carga de Dimensiones ---")
        
        # DimDate
        df_date = transform.transform_date(settings.get("START_DATE", "2011-01-01"), settings.get("END_DATE", "2025-12-31"))
        load.load_dimension(df_date, "DimDate", dwh_conn)
        
        # DimSalesTerritory
        raw_terr = extract.extract_sales_territories(oltp_conn)
        df_terr = transform.transform_territories(raw_terr)
        lookups["territory"] = load.load_dimension(df_terr, "DimSalesTerritory", dwh_conn, identity_col="SalesTerritoryKey")
        
        # DimGeography
        raw_geo = extract.extract_geography(oltp_conn)
        df_geo = transform.transform_geography(raw_geo, lookups["territory"])
        lookups["geography"] = load.load_dimension(df_geo, "DimGeography", dwh_conn, identity_col="GeographyKey")
        
        # Jerarquía DimProduct (Snowflake)
        raw_cat, raw_subcat, raw_prod = extract.extract_product_hierarchy(oltp_conn)
        df_cat, df_subcat, df_prod = transform.transform_product_hierarchy(raw_cat, raw_subcat, raw_prod)
        loaded_cat = load.load_dimension(df_cat, "DimProductCategory", dwh_conn, identity_col="ProductCategoryKey")
        
        df_subcat = df_subcat.merge(
            loaded_cat[["CategoryAlternateKey", "ProductCategoryKey"]],
            left_on="category_fk", right_on="CategoryAlternateKey", how="left"
        ).drop(columns=["category_fk", "CategoryAlternateKey"], errors="ignore")
        loaded_subcat = load.load_dimension(df_subcat, "DimProductSubcategory", dwh_conn, identity_col="ProductSubcategoryKey")
        
        df_prod = df_prod.merge(
            loaded_subcat[["SubcategoryAlternateKey", "ProductSubcategoryKey"]],
            left_on="subcat_fk", right_on="SubcategoryAlternateKey", how="left"
        ).drop(columns=["subcat_fk", "SubcategoryAlternateKey"], errors="ignore")
        
        prod_to_load = df_prod.drop(columns=["product_source_id"], errors="ignore")
        loaded_prod = load.load_dimension(prod_to_load, "DimProduct", dwh_conn, identity_col="ProductKey")
        
        # Construir lookup con product_source_id y ProductKey
        df_prod_lookup = df_prod[["product_source_id", "ProductAlternateKey"]].merge(
            loaded_prod[["ProductAlternateKey", "ProductKey", "StandardCost"]],
            on="ProductAlternateKey", how="left"
        )
        lookups["product"] = df_prod_lookup
        
        # DimPromotion
        raw_prom = extract.extract_promotions(oltp_conn)
        df_prom = transform.transform_promotions(raw_prom)
        lookups["promotion"] = load.load_dimension(df_prom, "DimPromotion", dwh_conn, identity_col="PromotionKey")
        
        # DimCurrency
        raw_curr = extract.extract_currencies(oltp_conn)
        df_curr = transform.transform_currencies(raw_curr)
        lookups["currency"] = load.load_dimension(df_curr, "DimCurrency", dwh_conn, identity_col="CurrencyKey")
        
        # DimCustomer (Internet Sales)
        raw_cust = extract.extract_customers(oltp_conn)
        df_cust = transform.transform_customers(raw_cust, lookups["geography"])
        cust_to_load = df_cust.drop(columns=["customer_source_id"], errors="ignore")
        loaded_cust = load.load_dimension(cust_to_load, "DimCustomer", dwh_conn, identity_col="CustomerKey")
        lookups["customer"] = df_cust[["customer_source_id", "CustomerAlternateKey"]].merge(
            loaded_cust[["CustomerAlternateKey", "CustomerKey"]],
            on="CustomerAlternateKey", how="left"
        )
        
        # DimReseller (Reseller Sales)
        raw_reseller = extract.extract_resellers(oltp_conn)
        df_reseller = transform.transform_resellers(raw_reseller, lookups["geography"])
        reseller_to_load = df_reseller.drop(columns=["reseller_source_id"], errors="ignore")
        loaded_reseller = load.load_dimension(reseller_to_load, "DimReseller", dwh_conn, identity_col="ResellerKey")
        lookups["reseller"] = df_reseller[["reseller_source_id", "ResellerAlternateKey"]].merge(
            loaded_reseller[["ResellerAlternateKey", "ResellerKey"]],
            on="ResellerAlternateKey", how="left"
        )
        
        # DimEmployee (Reseller Sales)
        raw_emp = extract.extract_employees(oltp_conn)
        df_emp = transform.transform_employees(raw_emp, lookups["territory"])
        lookups["employee"] = load.load_dimension(df_emp, "DimEmployee", dwh_conn, identity_col="EmployeeKey")
        
        # DimSalesReason
        raw_reasons, _ = extract.extract_sales_reasons(oltp_conn)
        df_reason = raw_reasons.rename(columns={
            "salesreasonid": "SalesReasonAlternateKey",
            "name": "SalesReasonName",
            "reasontype": "SalesReasonReasonType"
        })
        lookups["sales_reason"] = load.load_dimension(df_reason, "DimSalesReason", dwh_conn, identity_col="SalesReasonKey")
        
        logger.info("Carga de todas las dimensiones completada exitosamente.")
        
    # 4. Flujo de Carga de Hechos
    if settings.get("LOAD_FACTS", True):
        logger.info("--- Fase 2: Extracción, Transformación y Carga de Tablas de Hechos ---")
        
        base_fact_cols = [
            "ProductKey", "OrderDateKey", "DueDateKey", "ShipDateKey",
            "PromotionKey", "CurrencyKey", "SalesTerritoryKey",
            "SalesOrderNumber", "SalesOrderLineNumber", "RevisionNumber",
            "OrderQuantity", "UnitPrice", "ExtendedAmount", "UnitPriceDiscountPct",
            "DiscountAmount", "ProductStandardCost", "TotalProductCost", "SalesAmount",
            "TaxAmt", "Freight", "OrderDate", "DueDate", "ShipDate"
        ]
        
        # 4.1 FactInternetSales (OnlineOrderFlag = 1)
        h_inet, d_inet = extract.extract_sales_orders(oltp_conn, online_flag=1)
        fact_inet = transform.transform_fact_sales(h_inet, d_inet, lookups, is_internet=True)
        inet_cols = base_fact_cols + ["CustomerKey"]
        load.load_fact(fact_inet, "FactInternetSales", inet_cols, dwh_conn)
        
        # 4.2 FactResellerSales (OnlineOrderFlag = 0)
        h_reseller, d_reseller = extract.extract_sales_orders(oltp_conn, online_flag=0)
        fact_reseller = transform.transform_fact_sales(h_reseller, d_reseller, lookups, is_internet=False)
        reseller_cols = base_fact_cols + ["ResellerKey", "EmployeeKey"]
        load.load_fact(fact_reseller, "FactResellerSales", reseller_cols, dwh_conn)
        
        # 4.3 FactInternetSalesReason (Factless Fact Table)
        _, raw_order_reasons = extract.extract_sales_reasons(oltp_conn)
        if not raw_order_reasons.empty and "sales_reason" in lookups:
            reasons_lookup = lookups["sales_reason"]
            order_reasons_merged = raw_order_reasons.merge(
                h_inet[["salesorderid", "salesordernumber"]], on="salesorderid", how="inner"
            ).merge(
                d_inet[["salesorderid", "salesorderdetailid"]], on="salesorderid", how="inner"
            ).merge(
                reasons_lookup[["SalesReasonAlternateKey", "SalesReasonKey"]],
                left_on="salesreasonid", right_on="SalesReasonAlternateKey", how="inner"
            )
            order_reasons_merged = order_reasons_merged.rename(columns={
                "salesordernumber": "SalesOrderNumber",
                "salesorderdetailid": "SalesOrderLineNumber"
            })
            fact_reason_cols = ["SalesOrderNumber", "SalesOrderLineNumber", "SalesReasonKey"]
            load.load_fact(order_reasons_merged, "FactInternetSalesReason", fact_reason_cols, dwh_conn)
            
        logger.info("Carga de tablas de hechos completada exitosamente.")
        
    logger.info("================================================================")
    logger.info("Pipeline ETL finalizado exitosamente en SQL Server.")
    logger.info("================================================================")

if __name__ == "__main__":
    run_pipeline()

import pandas as pd
import numpy as np
import logging

logger = logging.getLogger("ETL_AW")

def transform_date(start_date: str = "2011-01-01", end_date: str = "2025-12-31") -> pd.DataFrame:
    logger.info(f"Generando dimensión fecha calendario entre {start_date} y {end_date}...")
    dates = pd.date_range(start=start_date, end=end_date, freq="D")
    df_date = pd.DataFrame({"full_date": dates})
    
    df_date["date_key"] = df_date["full_date"].dt.strftime("%Y%m%d").astype(int)
    df_date["day_number_of_week"] = df_date["full_date"].dt.dayofweek + 1
    df_date["day_name_of_week"] = df_date["full_date"].dt.day_name()
    df_date["day_number_of_month"] = df_date["full_date"].dt.day
    df_date["day_number_of_year"] = df_date["full_date"].dt.dayofyear
    df_date["week_number_of_year"] = df_date["full_date"].dt.isocalendar().week.astype(int)
    df_date["month_name"] = df_date["full_date"].dt.month_name()
    df_date["month_number_of_year"] = df_date["full_date"].dt.month
    df_date["calendar_quarter"] = df_date["full_date"].dt.quarter
    df_date["calendar_year"] = df_date["full_date"].dt.year
    df_date["calendar_semester"] = np.where(df_date["calendar_quarter"] <= 2, 1, 2)
    df_date["is_weekend"] = df_date["day_number_of_week"].isin([6, 7])
    
    return df_date

def transform_territories(df: pd.DataFrame) -> pd.DataFrame:
    df_out = df.copy()
    df_out = df_out.rename(columns={"territoryid": "territory_alternate_key"})
    return df_out

def transform_geography(df_geo: pd.DataFrame, df_territory_lookup: pd.DataFrame) -> pd.DataFrame:
    df_out = df_geo.copy()
    if not df_territory_lookup.empty and "territory_alternate_key" in df_territory_lookup.columns:
        df_out = df_out.merge(
            df_territory_lookup[["sales_territory_key", "territory_alternate_key"]],
            left_on="territoryid",
            right_on="territory_alternate_key",
            how="left"
        )
    else:
        df_out["sales_territory_key"] = None
        
    df_out = df_out.drop(columns=["addressid", "territoryid", "territory_alternate_key"], errors="ignore")
    df_out = df_out.drop_duplicates()
    return df_out

def transform_product_hierarchy(
    df_cat: pd.DataFrame,
    df_subcat: pd.DataFrame,
    df_prod: pd.DataFrame
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    # 1. Categoría
    cat_out = df_cat.rename(columns={"productcategoryid": "category_alternate_key", "name": "category_name"})
    
    # 2. Subcategoría
    subcat_out = df_subcat.rename(columns={
        "productsubcategoryid": "subcategory_alternate_key",
        "name": "subcategory_name"
    })
    
    # 3. Producto
    prod_out = df_prod.rename(columns={
        "productid": "product_source_id",
        "productnumber": "product_alternate_key",
        "standardcost": "standard_cost",
        "safetystocklevel": "safety_stock_level",
        "reorderpoint": "reorder_point",
        "listprice": "list_price",
        "productline": "product_line"
    })
    prod_out["start_date"] = pd.to_datetime("2011-01-01")
    prod_out["end_date"] = None
    prod_out["status"] = "Current"
    
    return cat_out, subcat_out, prod_out

def transform_promotions(df: pd.DataFrame) -> pd.DataFrame:
    return df.rename(columns={
        "specialofferid": "promotion_alternate_key",
        "description": "english_promotion_name",
        "discountpct": "discount_pct",
        "type": "english_promotion_type",
        "category": "english_promotion_category",
        "startdate": "start_date",
        "enddate": "end_date",
        "minqty": "min_qty",
        "maxqty": "max_qty"
    })

def transform_currencies(df: pd.DataFrame) -> pd.DataFrame:
    return df.rename(columns={
        "currencycode": "currency_alternate_key",
        "name": "currency_name"
    })

def transform_customers(df: pd.DataFrame) -> pd.DataFrame:
    df_out = df.copy()
    df_out = df_out.rename(columns={
        "customerid": "customer_source_id",
        "accountnumber": "customer_alternate_key",
        "firstname": "first_name",
        "middlename": "middle_name",
        "lastname": "last_name",
        "emailaddress": "email_address",
        "phonenumber": "phone"
    })
    df_out["education"] = "N/A"
    df_out["occupation"] = "N/A"
    df_out["total_children"] = 0
    df_out["yearly_income"] = 0.0
    return df_out.drop_duplicates(subset=["customer_alternate_key"])

def transform_resellers(df: pd.DataFrame) -> pd.DataFrame:
    df_out = df.copy()
    df_out = df_out.rename(columns={
        "storeid": "reseller_source_id",
        "accountnumber": "reseller_alternate_key",
        "store_name": "reseller_name"
    })
    df_out["business_type"] = "Warehouse"
    df_out["number_employees"] = None
    df_out["annual_sales"] = None
    return df_out.drop_duplicates(subset=["reseller_alternate_key"])

def transform_employees(df: pd.DataFrame) -> pd.DataFrame:
    df_out = df.copy()
    df_out = df_out.rename(columns={
        "employeeid": "employee_alternate_key",
        "firstname": "first_name",
        "lastname": "last_name",
        "jobtitle": "title",
        "hiredate": "hire_date",
        "birthdate": "birth_date"
    })
    return df_out.drop_duplicates(subset=["employee_alternate_key"])

def transform_fact_sales(
    df_headers: pd.DataFrame,
    df_details: pd.DataFrame,
    lookups: dict,
    is_internet: bool = True
) -> pd.DataFrame:
    """
    Transforma y calcula medidas aditivas y no aditivas para ventas por Internet o Revendedores.
    """
    logger.info(f"Transformando hechos de ventas ({'Internet' if is_internet else 'Reseller'})...")
    
    # Cruce Header + Detail
    merged = df_details.merge(df_headers, on="salesorderid", how="inner")
    
    # Formateo de fechas a Surrogate Keys numéricas (YYYYMMDD)
    merged["order_date_key"] = pd.to_datetime(merged["orderdate"]).dt.strftime("%Y%m%d").astype(int)
    merged["due_date_key"] = pd.to_datetime(merged["duedate"]).dt.strftime("%Y%m%d").astype(int)
    merged["ship_date_key"] = pd.to_datetime(merged["shipdate"]).fillna(merged["orderdate"]).dt.strftime("%Y%m%d").astype(int)
    
    # Claves degeneradas
    merged["sales_order_number"] = merged["salesordernumber"]
    merged["sales_order_line_number"] = merged["salesorderdetailid"]
    merged["order_quantity"] = merged["orderqty"]
    merged["unit_price"] = merged["unitprice"].astype(float)
    merged["unit_price_discount_pct"] = merged["unitpricediscount"].astype(float)
    
    # Indicadores y medidas calculadas
    merged["extended_amount"] = (merged["order_quantity"] * merged["unit_price"]).round(2)
    merged["discount_amount"] = (merged["extended_amount"] * merged["unit_price_discount_pct"]).round(2)
    merged["sales_amount"] = (merged["extended_amount"] - merged["discount_amount"]).round(2)
    
    # Prorrateo de impuestos y fletes por línea de venta
    subtotal = np.where(merged["subtotal"] > 0, merged["subtotal"], 1.0)
    line_weight = (merged["linetotal"] / subtotal).clip(0, 1)
    merged["tax_amt"] = (merged["taxamt"] * line_weight).round(2)
    merged["freight"] = (merged["freight"] * line_weight).round(2)
    
    # Mapeo de Surrogate Keys desde Lookups
    prod_lookup = lookups.get("product")
    if prod_lookup is not None and not prod_lookup.empty:
        merged = merged.merge(prod_lookup[["product_source_id", "product_key", "standard_cost"]],
                              left_on="productid", right_on="product_source_id", how="left")
        merged["product_standard_cost"] = merged["standard_cost"].fillna(0.0)
        merged["total_product_cost"] = (merged["order_quantity"] * merged["product_standard_cost"]).round(2)
    else:
        merged["product_key"] = 1
        merged["product_standard_cost"] = 0.0
        merged["total_product_cost"] = 0.0
        
    terr_lookup = lookups.get("territory")
    if terr_lookup is not None and not terr_lookup.empty:
        merged = merged.merge(terr_lookup[["territory_alternate_key", "sales_territory_key"]],
                              left_on="territoryid", right_on="territory_alternate_key", how="left")
    else:
        merged["sales_territory_key"] = 1
        
    prom_lookup = lookups.get("promotion")
    if prom_lookup is not None and not prom_lookup.empty:
        merged = merged.merge(prom_lookup[["promotion_alternate_key", "promotion_key"]],
                              left_on="specialofferid", right_on="promotion_alternate_key", how="left")
    else:
        merged["promotion_key"] = 1
        
    curr_lookup = lookups.get("currency")
    merged["currency_key"] = 1 # Valor base USD o mapeado
    
    if is_internet:
        cust_lookup = lookups.get("customer")
        if cust_lookup is not None and not cust_lookup.empty:
            merged = merged.merge(cust_lookup[["customer_source_id", "customer_key"]],
                                  left_on="customerid", right_on="customer_source_id", how="left")
        else:
            merged["customer_key"] = 1
    else:
        reseller_lookup = lookups.get("reseller")
        if reseller_lookup is not None and not reseller_lookup.empty:
            merged = merged.merge(reseller_lookup[["reseller_source_id", "reseller_key"]],
                                  left_on="customerid", right_on="reseller_source_id", how="left")
        else:
            merged["reseller_key"] = 1
            
        emp_lookup = lookups.get("employee")
        if emp_lookup is not None and not emp_lookup.empty:
            merged = merged.merge(emp_lookup[["employee_alternate_key", "employee_key"]],
                                  left_on="salespersonid", right_on="employee_alternate_key", how="left")
        else:
            merged["employee_key"] = 1
            
    cols_to_fill = ["product_key", "sales_territory_key", "promotion_key", "currency_key"]
    if is_internet:
        cols_to_fill.append("customer_key")
    else:
        cols_to_fill.extend(["reseller_key", "employee_key"])
        
    for c in cols_to_fill:
        merged[c] = merged[c].fillna(1).astype(int)
        
    return merged

import pandas as pd
import numpy as np
import logging

logger = logging.getLogger("ETL_AW")

def transform_date(start_date: str = "2011-01-01", end_date: str = "2025-12-31") -> pd.DataFrame:
    logger.info(f"Generando dimensión fecha calendario entre {start_date} y {end_date}...")
    dates = pd.date_range(start=start_date, end=end_date, freq="D")
    df_date = pd.DataFrame({"FullDate": dates})
    
    df_date["DateKey"] = df_date["FullDate"].dt.strftime("%Y%m%d").astype(int)
    df_date["DayNumberOfWeek"] = df_date["FullDate"].dt.dayofweek + 1
    df_date["DayNameOfWeek"] = df_date["FullDate"].dt.day_name()
    df_date["DayNumberOfMonth"] = df_date["FullDate"].dt.day
    df_date["DayNumberOfYear"] = df_date["FullDate"].dt.dayofyear
    df_date["WeekNumberOfYear"] = df_date["FullDate"].dt.isocalendar().week.astype(int)
    df_date["MonthName"] = df_date["FullDate"].dt.month_name()
    df_date["MonthNumberOfYear"] = df_date["FullDate"].dt.month
    df_date["CalendarQuarter"] = df_date["FullDate"].dt.quarter
    df_date["CalendarYear"] = df_date["FullDate"].dt.year
    df_date["CalendarSemester"] = np.where(df_date["CalendarQuarter"] <= 2, 1, 2)
    df_date["IsWeekend"] = df_date["DayNumberOfWeek"].isin([6, 7]).astype(int)
    
    return df_date

def transform_territories(df: pd.DataFrame) -> pd.DataFrame:
    df_out = df.copy()
    df_out = df_out.rename(columns={
        "territoryid": "TerritoryAlternateKey",
        "territory_name": "TerritoryName",
        "countryregioncode": "CountryRegionCode",
        "territory_group": "TerritoryGroup"
    })
    return df_out

def transform_geography(df_geo: pd.DataFrame, df_territory_loaded: pd.DataFrame) -> pd.DataFrame:
    df_out = df_geo.copy()
    if not df_territory_loaded.empty and "TerritoryAlternateKey" in df_territory_loaded.columns:
        df_out = df_out.merge(
            df_territory_loaded[["SalesTerritoryKey", "TerritoryAlternateKey"]],
            left_on="territoryid",
            right_on="TerritoryAlternateKey",
            how="left"
        )
    else:
        df_out["SalesTerritoryKey"] = None
        
    df_out = df_out.rename(columns={
        "city": "City",
        "stateprovincecode": "StateProvinceCode",
        "state_province_name": "StateProvinceName",
        "countryregioncode": "CountryRegionCode",
        "country_region_name": "CountryRegionName",
        "postalcode": "PostalCode"
    })
    
    keep_cols = ["City", "StateProvinceCode", "StateProvinceName", "CountryRegionCode", "CountryRegionName", "PostalCode", "SalesTerritoryKey"]
    df_out = df_out[[c for c in keep_cols if c in df_out.columns]].drop_duplicates()
    return df_out

def transform_product_hierarchy(
    df_cat: pd.DataFrame,
    df_subcat: pd.DataFrame,
    df_prod: pd.DataFrame
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    # 1. Categoría
    cat_out = df_cat.rename(columns={
        "productcategoryid": "CategoryAlternateKey",
        "name": "CategoryName"
    })
    
    # 2. Subcategoría
    subcat_out = df_subcat.rename(columns={
        "productsubcategoryid": "SubcategoryAlternateKey",
        "productcategoryid": "category_fk",
        "name": "SubcategoryName"
    })
    
    # 3. Producto
    prod_out = df_prod.rename(columns={
        "productid": "product_source_id",
        "productnumber": "ProductAlternateKey",
        "product_name": "ProductName",
        "standardcost": "StandardCost",
        "color": "Color",
        "safetystocklevel": "SafetyStockLevel",
        "reorderpoint": "ReorderPoint",
        "listprice": "ListPrice",
        "size": "Size",
        "productline": "ProductLine",
        "class": "Class",
        "style": "Style",
        "model_name": "ModelName",
        "productsubcategoryid": "subcat_fk"
    })
    prod_out["StartDate"] = pd.to_datetime("2011-01-01")
    prod_out["EndDate"] = None
    prod_out["Status"] = "Current"
    
    return cat_out, subcat_out, prod_out

def transform_promotions(df: pd.DataFrame) -> pd.DataFrame:
    return df.rename(columns={
        "specialofferid": "PromotionAlternateKey",
        "description": "EnglishPromotionName",
        "discountpct": "DiscountPct",
        "type": "EnglishPromotionType",
        "category": "EnglishPromotionCategory",
        "startdate": "StartDate",
        "enddate": "EndDate",
        "minqty": "MinQty",
        "maxqty": "MaxQty"
    })

def transform_currencies(df: pd.DataFrame) -> pd.DataFrame:
    return df.rename(columns={
        "currencycode": "CurrencyAlternateKey",
        "name": "CurrencyName"
    })

def transform_customers(df: pd.DataFrame) -> pd.DataFrame:
    df_out = df.copy()
    df_out = df_out.rename(columns={
        "customerid": "customer_source_id",
        "accountnumber": "CustomerAlternateKey",
        "title": "Title",
        "firstname": "FirstName",
        "middlename": "MiddleName",
        "lastname": "LastName",
        "emailaddress": "EmailAddress",
        "phonenumber": "Phone"
    })
    df_out["Education"] = "Bachelors"
    df_out["Occupation"] = "Professional"
    df_out["TotalChildren"] = 0
    df_out["YearlyIncome"] = 50000.00
    df_out["GeographyKey"] = None
    return df_out.drop_duplicates(subset=["CustomerAlternateKey"])

def transform_resellers(df: pd.DataFrame) -> pd.DataFrame:
    df_out = df.copy()
    df_out = df_out.rename(columns={
        "storeid": "reseller_source_id",
        "accountnumber": "ResellerAlternateKey",
        "store_name": "ResellerName"
    })
    df_out["BusinessType"] = "Warehouse"
    df_out["NumberEmployees"] = 25
    df_out["AnnualSales"] = 300000.00
    df_out["AnnualRevenue"] = 30000.00
    df_out["YearOpened"] = 2000
    df_out["GeographyKey"] = None
    return df_out.drop_duplicates(subset=["ResellerAlternateKey"])

def transform_employees(df: pd.DataFrame) -> pd.DataFrame:
    df_out = df.copy()
    df_out = df_out.rename(columns={
        "employeeid": "EmployeeAlternateKey",
        "firstname": "FirstName",
        "lastname": "LastName",
        "jobtitle": "Title",
        "hiredate": "HireDate",
        "birthdate": "BirthDate",
        "department_name": "DepartmentName"
    })
    df_out["SalesTerritoryKey"] = None
    return df_out.drop_duplicates(subset=["EmployeeAlternateKey"])

def transform_fact_sales(
    df_headers: pd.DataFrame,
    df_details: pd.DataFrame,
    lookups: dict,
    is_internet: bool = True
) -> pd.DataFrame:
    canal = "Internet" if is_internet else "Reseller"
    logger.info(f"Calculando indicadores y medidas para Fact{canal}Sales...")
    
    merged = df_details.merge(df_headers, on="salesorderid", how="inner")
    
    # 1. Claves de fecha en formato entero YYYYMMDD (Role-playing)
    merged["OrderDateKey"] = pd.to_datetime(merged["orderdate"]).dt.strftime("%Y%m%d").astype(int)
    merged["DueDateKey"] = pd.to_datetime(merged["duedate"]).dt.strftime("%Y%m%d").astype(int)
    merged["ShipDateKey"] = pd.to_datetime(merged["shipdate"]).fillna(merged["orderdate"]).dt.strftime("%Y%m%d").astype(int)
    
    # 2. Clave degenerada y cantidades
    merged["SalesOrderNumber"] = merged["salesordernumber"]
    merged["SalesOrderLineNumber"] = merged["salesorderdetailid"]
    merged["RevisionNumber"] = merged["revisionnumber"]
    merged["OrderQuantity"] = merged["orderqty"]
    merged["UnitPrice"] = merged["unitprice"].astype(float).round(2)
    merged["UnitPriceDiscountPct"] = merged["unitpricediscount"].astype(float).round(4)
    
    # 3. Medidas financieras
    merged["ExtendedAmount"] = (merged["OrderQuantity"] * merged["UnitPrice"]).round(2)
    merged["DiscountAmount"] = (merged["ExtendedAmount"] * merged["UnitPriceDiscountPct"]).round(2)
    merged["SalesAmount"] = (merged["ExtendedAmount"] - merged["DiscountAmount"]).round(2)
    
    # 4. Prorrateo de impuestos y fletes
    subtotal = np.where(merged["subtotal"] > 0, merged["subtotal"], 1.0)
    line_weight = (merged["linetotal"] / subtotal).clip(0, 1)
    merged["TaxAmt"] = (merged["taxamt"] * line_weight).round(2)
    merged["Freight"] = (merged["freight"] * line_weight).round(2)
    
    # 5. Fechas y atributos
    merged["OrderDate"] = pd.to_datetime(merged["orderdate"])
    merged["DueDate"] = pd.to_datetime(merged["duedate"])
    merged["ShipDate"] = pd.to_datetime(merged["shipdate"])
    
    # 6. Mapeo de Surrogate Keys
    # Producto
    prod_lookup = lookups.get("product")
    if prod_lookup is not None and not prod_lookup.empty:
        merged = merged.merge(
            prod_lookup[["product_source_id", "ProductKey", "StandardCost"]],
            left_on="productid", right_on="product_source_id", how="left"
        )
        merged["ProductStandardCost"] = merged["StandardCost"].fillna(0.0).round(2)
        merged["TotalProductCost"] = (merged["OrderQuantity"] * merged["ProductStandardCost"]).round(2)
    else:
        merged["ProductKey"] = 1
        merged["ProductStandardCost"] = 0.0
        merged["TotalProductCost"] = 0.0
        
    # Territorio
    terr_lookup = lookups.get("territory")
    if terr_lookup is not None and not terr_lookup.empty:
        merged = merged.merge(
            terr_lookup[["TerritoryAlternateKey", "SalesTerritoryKey"]],
            left_on="territoryid", right_on="TerritoryAlternateKey", how="left"
        )
    else:
        merged["SalesTerritoryKey"] = 1
        
    # Promoción
    prom_lookup = lookups.get("promotion")
    if prom_lookup is not None and not prom_lookup.empty:
        merged = merged.merge(
            prom_lookup[["PromotionAlternateKey", "PromotionKey"]],
            left_on="specialofferid", right_on="PromotionAlternateKey", how="left"
        )
    else:
        merged["PromotionKey"] = 1
        
    # Moneda
    curr_lookup = lookups.get("currency")
    merged["CurrencyKey"] = 1
    
    # Claves específicas por canal
    if is_internet:
        cust_lookup = lookups.get("customer")
        if cust_lookup is not None and not cust_lookup.empty:
            merged = merged.merge(
                cust_lookup[["customer_source_id", "CustomerKey"]],
                left_on="customerid", right_on="customer_source_id", how="left"
            )
        else:
            merged["CustomerKey"] = 1
    else:
        reseller_lookup = lookups.get("reseller")
        if reseller_lookup is not None and not reseller_lookup.empty:
            merged = merged.merge(
                reseller_lookup[["reseller_source_id", "ResellerKey"]],
                left_on="customerid", right_on="reseller_source_id", how="left"
            )
        else:
            merged["ResellerKey"] = 1
            
        emp_lookup = lookups.get("employee")
        if emp_lookup is not None and not emp_lookup.empty:
            merged = merged.merge(
                emp_lookup[["EmployeeAlternateKey", "EmployeeKey"]],
                left_on="salespersonid", right_on="EmployeeAlternateKey", how="left"
            )
        else:
            merged["EmployeeKey"] = 1
            
    # Llenado de nulos para integridad de claves
    key_cols = ["ProductKey", "SalesTerritoryKey", "PromotionKey", "CurrencyKey"]
    if is_internet:
        key_cols.append("CustomerKey")
    else:
        key_cols.extend(["ResellerKey", "EmployeeKey"])
        
    for k in key_cols:
        merged[k] = merged[k].fillna(1).astype(int)
        
    return merged

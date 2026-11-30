import pandas as pd
import numpy as np
import logging
import xml.etree.ElementTree as ET

logger = logging.getLogger("ETL_AW")

_YEARLY_INCOME_MAP = {
    "0-25000": 20000.00,
    "25001-50000": 40000.00,
    "50001-75000": 60000.00,
    "75001-100000": 90000.00,
    "greater than 100000": 120000.00,
}

_BUSINESS_TYPE_MAP = {
    "BM": "Value Added Reseller",
    "BS": "Specialty Bike Shop",
    "OS": "Warehouse",
}

def _parse_xml_tags(xml_str: str | None) -> dict[str, str]:
    """Extrae etiquetas clave-valor desde la columna XML Demographics sin depender del namespace."""
    if not xml_str or not isinstance(xml_str, str):
        return {}
    try:
        root = ET.fromstring(xml_str)
    except ET.ParseError:
        return {}
    return {
        elem.tag.split("}", 1)[-1]: elem.text.strip()
        for elem in root
        if elem.text and elem.text.strip()
    }

def _parse_iso_date(val: str | None):
    if not val:
        return None
    ts = pd.to_datetime(val.rstrip("Z"), errors="coerce")
    return ts.date() if pd.notna(ts) else None

def _parse_int(val: str | None):
    if val is None:
        return None
    try:
        return int(float(val))
    except (ValueError, TypeError):
        return None

def _parse_float(val: str | None):
    if val is None:
        return None
    try:
        return float(val)
    except (ValueError, TypeError):
        return None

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

def _map_geography_key(df_out: pd.DataFrame, df_geo_loaded: pd.DataFrame | None) -> pd.DataFrame:
    """Asigna GeographyKey desde DimGeography usando City + StateProvinceCode + PostalCode."""
    if df_geo_loaded is None or df_geo_loaded.empty:
        df_out["GeographyKey"] = None
        return df_out

    geo_map = df_geo_loaded[["GeographyKey", "City", "StateProvinceCode", "PostalCode"]].dropna(
        subset=["City", "StateProvinceCode", "PostalCode"]
    ).copy()
    for col in ("City", "StateProvinceCode", "PostalCode"):
        geo_map[col] = geo_map[col].astype(str).str.strip()

    has_addr = df_out["city"].notna() & df_out["stateprovincecode"].notna() & df_out["postalcode"].notna()
    df_out["_city_k"] = df_out["city"].where(has_addr, "").astype(str).str.strip()
    df_out["_state_k"] = df_out["stateprovincecode"].where(has_addr, "").astype(str).str.strip()
    df_out["_zip_k"] = df_out["postalcode"].where(has_addr, "").astype(str).str.strip()

    df_out = df_out.merge(
        geo_map,
        left_on=["_city_k", "_state_k", "_zip_k"],
        right_on=["City", "StateProvinceCode", "PostalCode"],
        how="left"
    )
    df_out["GeographyKey"] = pd.Series(
        [int(x) if pd.notna(x) else None for x in df_out["GeographyKey"]],
        index=df_out.index,
        dtype=object
    )
    return df_out.drop(
        columns=["_city_k", "_state_k", "_zip_k", "City", "StateProvinceCode", "PostalCode"],
        errors="ignore"
    )

def transform_customers(df: pd.DataFrame, df_geo_loaded: pd.DataFrame | None = None) -> pd.DataFrame:
    df_out = df.copy()
    df_out = df_out.rename(columns={
        "customerid": "customer_source_id",
        "accountnumber": "CustomerAlternateKey",
        "title": "Title",
        "firstname": "FirstName",
        "middlename": "MiddleName",
        "lastname": "LastName",
        "emailaddress": "EmailAddress",
        "phonenumber": "Phone",
        "addressline1": "AddressLine1",
        "addressline2": "AddressLine2"
    })
    df_out = df_out.drop_duplicates(subset=["CustomerAlternateKey"])
    df_out = _map_geography_key(df_out, df_geo_loaded)

    parsed = [_parse_xml_tags(x) for x in df_out.get("demographics_xml", [None] * len(df_out))]
    df_out["BirthDate"] = pd.Series([_parse_iso_date(d.get("BirthDate")) for d in parsed], index=df_out.index, dtype=object)
    df_out["DateFirstPurchase"] = pd.Series([_parse_iso_date(d.get("DateFirstPurchase")) for d in parsed], index=df_out.index, dtype=object)
    df_out["MaritalStatus"] = pd.Series([d.get("MaritalStatus")[:1] if d.get("MaritalStatus") else None for d in parsed], index=df_out.index, dtype=object)
    df_out["Gender"] = pd.Series([d.get("Gender")[:1] if d.get("Gender") else None for d in parsed], index=df_out.index, dtype=object)
    df_out["TotalChildren"] = pd.Series([_parse_int(d.get("TotalChildren")) for d in parsed], index=df_out.index, dtype=object)
    df_out["Education"] = pd.Series([d.get("Education") for d in parsed], index=df_out.index, dtype=object)
    df_out["Occupation"] = pd.Series([d.get("Occupation") for d in parsed], index=df_out.index, dtype=object)
    df_out["YearlyIncome"] = pd.Series([_YEARLY_INCOME_MAP.get(d.get("YearlyIncome")) for d in parsed], index=df_out.index, dtype=object)
    return df_out

def transform_resellers(df: pd.DataFrame, df_geo_loaded: pd.DataFrame | None = None) -> pd.DataFrame:
    df_out = df.copy()
    df_out = df_out.rename(columns={
        "customerid": "reseller_source_id",
        "accountnumber": "ResellerAlternateKey",
        "store_name": "ResellerName",
        "phonenumber": "Phone",
        "addressline1": "AddressLine1",
        "addressline2": "AddressLine2"
    })
    df_out = df_out.drop_duplicates(subset=["ResellerAlternateKey"])
    df_out = _map_geography_key(df_out, df_geo_loaded)

    parsed = [_parse_xml_tags(x) for x in df_out.get("demographics_xml", [None] * len(df_out))]
    df_out["BusinessType"] = pd.Series([_BUSINESS_TYPE_MAP.get(d.get("BusinessType"), d.get("BusinessType")) for d in parsed], index=df_out.index, dtype=object)
    df_out["NumberEmployees"] = pd.Series([_parse_int(d.get("NumberEmployees")) for d in parsed], index=df_out.index, dtype=object)
    df_out["AnnualSales"] = pd.Series([_parse_float(d.get("AnnualSales")) for d in parsed], index=df_out.index, dtype=object)
    df_out["AnnualRevenue"] = pd.Series([_parse_float(d.get("AnnualRevenue")) for d in parsed], index=df_out.index, dtype=object)
    df_out["YearOpened"] = pd.Series([_parse_int(d.get("YearOpened")) for d in parsed], index=df_out.index, dtype=object)
    return df_out

def transform_employees(df: pd.DataFrame, df_territory_loaded: pd.DataFrame | None = None) -> pd.DataFrame:
    df_out = df.copy()
    df_out = df_out.rename(columns={
        "employeeid": "EmployeeAlternateKey",
        "firstname": "FirstName",
        "lastname": "LastName",
        "jobtitle": "Title",
        "hiredate": "HireDate",
        "birthdate": "BirthDate",
        "emailaddress": "EmailAddress",
        "phonenumber": "Phone",
        "department_name": "DepartmentName"
    })
    df_out = df_out.drop_duplicates(subset=["EmployeeAlternateKey"])
    if df_territory_loaded is not None and not df_territory_loaded.empty:
        df_out = df_out.merge(
            df_territory_loaded[["TerritoryAlternateKey", "SalesTerritoryKey"]],
            left_on="territoryid", right_on="TerritoryAlternateKey", how="left"
        )
        df_out["SalesTerritoryKey"] = pd.Series(
            [int(x) if pd.notna(x) else None for x in df_out["SalesTerritoryKey"]],
            index=df_out.index,
            dtype=object
        )
        df_out = df_out.drop(columns=["TerritoryAlternateKey"], errors="ignore")
    else:
        df_out["SalesTerritoryKey"] = None
    return df_out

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
    if curr_lookup is not None and not curr_lookup.empty and "currency_code" in merged.columns:
        curr_map = curr_lookup[["CurrencyAlternateKey", "CurrencyKey"]].copy()
        curr_map["CurrencyAlternateKey"] = curr_map["CurrencyAlternateKey"].astype(str).str.strip()
        merged["currency_code"] = merged["currency_code"].astype(str).str.strip()
        merged = merged.merge(
            curr_map,
            left_on="currency_code", right_on="CurrencyAlternateKey", how="left"
        )
    else:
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

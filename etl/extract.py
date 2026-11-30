import pandas as pd
from sqlalchemy.engine import Engine
import logging

logger = logging.getLogger("ETL_AW")

def _normalize_cols(df: pd.DataFrame) -> pd.DataFrame:
    df.columns = [str(c).lower() for c in df.columns]
    return df

def extract_sales_territories(oltp_conn: Engine) -> pd.DataFrame:
    query = """
        SELECT TerritoryID, Name AS territory_name, CountryRegionCode, [Group] AS territory_group
        FROM Sales.SalesTerritory;
    """
    logger.info("Extrayendo territorios de ventas desde SQL Server...")
    return _normalize_cols(pd.read_sql_query(query, oltp_conn))

def extract_geography(oltp_conn: Engine) -> pd.DataFrame:
    query = """
        SELECT 
            a.AddressID,
            a.City,
            sp.StateProvinceCode,
            sp.Name AS state_province_name,
            cr.CountryRegionCode,
            cr.Name AS country_region_name,
            a.PostalCode,
            sp.TerritoryID
        FROM Person.Address a
        JOIN Person.StateProvince sp ON a.StateProvinceID = sp.StateProvinceID
        JOIN Person.CountryRegion cr ON sp.CountryRegionCode = cr.CountryRegionCode;
    """
    logger.info("Extrayendo geografía normalizada desde SQL Server...")
    return _normalize_cols(pd.read_sql_query(query, oltp_conn))

def extract_product_hierarchy(oltp_conn: Engine) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    logger.info("Extrayendo catálogo y jerarquía de productos desde SQL Server...")
    df_cat = _normalize_cols(pd.read_sql_query("SELECT ProductCategoryID, Name FROM Production.ProductCategory;", oltp_conn))
    df_subcat = _normalize_cols(pd.read_sql_query("SELECT ProductSubcategoryID, ProductCategoryID, Name FROM Production.ProductSubcategory;", oltp_conn))
    df_prod = _normalize_cols(pd.read_sql_query("""
        SELECT 
            p.ProductID, p.ProductNumber, p.Name AS product_name, p.StandardCost,
            p.Color, p.SafetyStockLevel, p.ReorderPoint, p.ListPrice, p.Size,
            p.ProductLine, p.Class, p.Style, p.ProductSubcategoryID,
            pm.Name AS model_name
        FROM Production.Product p
        LEFT JOIN Production.ProductModel pm ON p.ProductModelID = pm.ProductModelID;
    """, oltp_conn))
    return df_cat, df_subcat, df_prod

def extract_promotions(oltp_conn: Engine) -> pd.DataFrame:
    logger.info("Extrayendo promociones y ofertas especiales desde SQL Server...")
    query = """
        SELECT SpecialOfferID, Description, DiscountPct, Type, Category, StartDate, EndDate, MinQty, MaxQty
        FROM Sales.SpecialOffer;
    """
    return _normalize_cols(pd.read_sql_query(query, oltp_conn))

def extract_currencies(oltp_conn: Engine) -> pd.DataFrame:
    logger.info("Extrayendo catálogo de monedas desde SQL Server...")
    return _normalize_cols(pd.read_sql_query("SELECT CurrencyCode, Name FROM Sales.Currency;", oltp_conn))

def extract_customers(oltp_conn: Engine) -> pd.DataFrame:
    logger.info("Extrayendo clientes individuales (Internet Sales) desde SQL Server...")
    query = """
        SELECT 
            c.CustomerID, c.AccountNumber, c.TerritoryID,
            p.Title, p.FirstName, p.MiddleName, p.LastName,
            CAST(p.Demographics AS NVARCHAR(MAX)) AS demographics_xml,
            ea.EmailAddress, pp.PhoneNumber,
            bea.AddressID, a.AddressLine1, a.AddressLine2,
            a.City, sp.StateProvinceCode, a.PostalCode
        FROM Sales.Customer c
        JOIN Person.Person p ON c.PersonID = p.BusinessEntityID
        LEFT JOIN Person.EmailAddress ea ON p.BusinessEntityID = ea.BusinessEntityID
        LEFT JOIN Person.PersonPhone pp ON p.BusinessEntityID = pp.BusinessEntityID
        LEFT JOIN Person.BusinessEntityAddress bea ON p.BusinessEntityID = bea.BusinessEntityID
        LEFT JOIN Person.Address a ON bea.AddressID = a.AddressID
        LEFT JOIN Person.StateProvince sp ON a.StateProvinceID = sp.StateProvinceID
        WHERE c.PersonID IS NOT NULL;
    """
    return _normalize_cols(pd.read_sql_query(query, oltp_conn))

def extract_resellers(oltp_conn: Engine) -> pd.DataFrame:
    logger.info("Extrayendo revendedores y tiendas mayoristas (Reseller Sales) desde SQL Server...")
    query = """
        SELECT 
            s.BusinessEntityID AS storeid,
            s.Name AS store_name,
            CAST(s.Demographics AS NVARCHAR(MAX)) AS demographics_xml,
            c.CustomerID,
            c.AccountNumber,
            c.TerritoryID,
            pp.PhoneNumber,
            bea.AddressID, a.AddressLine1, a.AddressLine2,
            a.City, sp.StateProvinceCode, a.PostalCode
        FROM Sales.Store s
        JOIN Sales.Customer c ON s.BusinessEntityID = c.StoreID
        LEFT JOIN Person.BusinessEntityContact bec ON s.BusinessEntityID = bec.BusinessEntityID
        LEFT JOIN Person.PersonPhone pp ON bec.PersonID = pp.BusinessEntityID
        LEFT JOIN Person.BusinessEntityAddress bea ON s.BusinessEntityID = bea.BusinessEntityID
        LEFT JOIN Person.Address a ON bea.AddressID = a.AddressID
        LEFT JOIN Person.StateProvince sp ON a.StateProvinceID = sp.StateProvinceID;
    """
    return _normalize_cols(pd.read_sql_query(query, oltp_conn))

def extract_employees(oltp_conn: Engine) -> pd.DataFrame:
    logger.info("Extrayendo empleados comerciales desde SQL Server...")
    query = """
        SELECT 
            e.BusinessEntityID AS employeeid,
            p.FirstName, p.LastName,
            e.JobTitle, e.HireDate, e.BirthDate,
            ea.EmailAddress, pp.PhoneNumber,
            sp.TerritoryID,
            d.Name AS department_name
        FROM HumanResources.Employee e
        JOIN Person.Person p ON e.BusinessEntityID = p.BusinessEntityID
        LEFT JOIN Person.EmailAddress ea ON p.BusinessEntityID = ea.BusinessEntityID
        LEFT JOIN Person.PersonPhone pp ON p.BusinessEntityID = pp.BusinessEntityID
        LEFT JOIN Sales.SalesPerson sp ON e.BusinessEntityID = sp.BusinessEntityID
        LEFT JOIN HumanResources.EmployeeDepartmentHistory edh ON e.BusinessEntityID = edh.BusinessEntityID AND edh.EndDate IS NULL
        LEFT JOIN HumanResources.Department d ON edh.DepartmentID = d.DepartmentID;
    """
    return _normalize_cols(pd.read_sql_query(query, oltp_conn))

def extract_sales_orders(oltp_conn: Engine, online_flag: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    canal = "Internet" if online_flag == 1 else "Reseller"
    logger.info(f"Extrayendo órdenes de venta canal {canal} (OnlineOrderFlag = {online_flag}) desde SQL Server...")
    
    header_query = f"""
        SELECT 
            soh.SalesOrderID, soh.SalesOrderNumber, soh.RevisionNumber, soh.OrderDate, soh.DueDate, soh.ShipDate,
            soh.Status, soh.OnlineOrderFlag, soh.CustomerID, soh.SalesPersonID, soh.TerritoryID,
            soh.CurrencyRateID, COALESCE(cr.ToCurrencyCode, 'USD') AS currency_code,
            soh.SubTotal, soh.TaxAmt, soh.Freight, soh.TotalDue
        FROM Sales.SalesOrderHeader AS soh
        LEFT JOIN Sales.CurrencyRate AS cr ON soh.CurrencyRateID = cr.CurrencyRateID
        WHERE soh.OnlineOrderFlag = {online_flag};
    """
    df_headers = _normalize_cols(pd.read_sql_query(header_query, oltp_conn))
    
    detail_query = f"""
        SELECT 
            sod.SalesOrderDetailID, sod.SalesOrderID, sod.OrderQty, sod.ProductID,
            sod.SpecialOfferID, sod.UnitPrice, sod.UnitPriceDiscount, sod.LineTotal
        FROM Sales.SalesOrderDetail sod
        JOIN Sales.SalesOrderHeader soh ON sod.SalesOrderID = soh.SalesOrderID
        WHERE soh.OnlineOrderFlag = {online_flag};
    """
    df_details = _normalize_cols(pd.read_sql_query(detail_query, oltp_conn))
    return df_headers, df_details

def extract_sales_reasons(oltp_conn: Engine) -> tuple[pd.DataFrame, pd.DataFrame]:
    logger.info("Extrayendo motivos de venta desde SQL Server...")
    reasons = _normalize_cols(pd.read_sql_query("SELECT SalesReasonID, Name, ReasonType FROM Sales.SalesReason;", oltp_conn))
    header_reasons = _normalize_cols(pd.read_sql_query("SELECT SalesOrderID, SalesReasonID FROM Sales.SalesOrderHeaderSalesReason;", oltp_conn))
    return reasons, header_reasons

import pandas as pd
from sqlalchemy.engine import Engine
import logging

logger = logging.getLogger("ETL_AW")

def extract_sales_territories(oltp_conn: Engine) -> pd.DataFrame:
    query = """
        SELECT territoryid, name AS territory_name, countryregioncode, "group" AS territory_group
        FROM sales.salesterritory;
    """
    logger.info("Extrayendo territorios de ventas...")
    return pd.read_sql_query(query, oltp_conn)

def extract_geography(oltp_conn: Engine) -> pd.DataFrame:
    query = """
        SELECT 
            a.addressid,
            a.city,
            sp.stateprovincecode,
            sp.name AS state_province_name,
            cr.countryregioncode,
            cr.name AS country_region_name,
            a.postalcode,
            sp.territoryid
        FROM person.address a
        JOIN person.stateprovince sp ON a.stateprovinceid = sp.stateprovinceid
        JOIN person.countryregion cr ON sp.countryregioncode = cr.countryregioncode;
    """
    logger.info("Extrayendo geografía normalizada...")
    return pd.read_sql_query(query, oltp_conn)

def extract_product_hierarchy(oltp_conn: Engine) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    logger.info("Extrayendo catálogo y jerarquía de productos...")
    df_cat = pd.read_sql_query("SELECT productcategoryid, name FROM production.productcategory;", oltp_conn)
    df_subcat = pd.read_sql_query("SELECT productsubcategoryid, productcategoryid, name FROM production.productsubcategory;", oltp_conn)
    df_prod = pd.read_sql_query("""
        SELECT 
            p.productid, p.productnumber, p.name AS product_name, p.standardcost,
            p.color, p.safetystocklevel, p.reorderpoint, p.listprice, p.size,
            p.productline, p.class, p.style, p.productsubcategoryid,
            pm.name AS model_name
        FROM production.product p
        LEFT JOIN production.productmodel pm ON p.productmodelid = pm.productmodelid;
    """, oltp_conn)
    return df_cat, df_subcat, df_prod

def extract_promotions(oltp_conn: Engine) -> pd.DataFrame:
    logger.info("Extrayendo promociones y ofertas especiales...")
    query = """
        SELECT specialofferid, description, discountpct, type, category, startdate, enddate, minqty, maxqty
        FROM sales.specialoffer;
    """
    return pd.read_sql_query(query, oltp_conn)

def extract_currencies(oltp_conn: Engine) -> pd.DataFrame:
    logger.info("Extrayendo catálogo de monedas...")
    return pd.read_sql_query("SELECT currencycode, name FROM sales.currency;", oltp_conn)

def extract_customers(oltp_conn: Engine) -> pd.DataFrame:
    logger.info("Extrayendo clientes individuales (Internet Sales)...")
    query = """
        SELECT 
            c.customerid, c.accountnumber, c.territoryid,
            p.title, p.firstname, p.middlename, p.lastname,
            ea.emailaddress, pp.phonenumber,
            bea.addressid
        FROM sales.customer c
        JOIN person.person p ON c.personid = p.businessentityid
        LEFT JOIN person.emailaddress ea ON p.businessentityid = ea.businessentityid
        LEFT JOIN person.personphone pp ON p.businessentityid = pp.businessentityid
        LEFT JOIN person.businessentityaddress bea ON p.businessentityid = bea.businessentityid
        WHERE c.personid IS NOT NULL;
    """
    return pd.read_sql_query(query, oltp_conn)

def extract_resellers(oltp_conn: Engine) -> pd.DataFrame:
    logger.info("Extrayendo revendedores y tiendas mayoristas (Reseller Sales)...")
    query = """
        SELECT 
            s.businessentityid AS storeid,
            s.name AS store_name,
            c.customerid,
            c.accountnumber,
            c.territoryid,
            bea.addressid
        FROM sales.store s
        JOIN sales.customer c ON s.businessentityid = c.storeid
        LEFT JOIN person.businessentityaddress bea ON s.businessentityid = bea.businessentityid;
    """
    return pd.read_sql_query(query, oltp_conn)

def extract_employees(oltp_conn: Engine) -> pd.DataFrame:
    logger.info("Extrayendo empleados comerciales...")
    query = """
        SELECT 
            e.businessentityid AS employeeid,
            p.firstname, p.lastname,
            e.jobtitle, e.hiredate, e.birthdate,
            sp.territoryid,
            d.name AS department_name
        FROM humanresources.employee e
        JOIN person.person p ON e.businessentityid = p.businessentityid
        LEFT JOIN sales.salesperson sp ON e.businessentityid = sp.businessentityid
        LEFT JOIN humanresources.employeedepartmenthistory edh ON e.businessentityid = edh.businessentityid AND edh.enddate IS NULL
        LEFT JOIN humanresources.department d ON edh.departmentid = d.departmentid;
    """
    return pd.read_sql_query(query, oltp_conn)

def extract_sales_orders(oltp_conn: Engine, online_flag: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Extrae encabezados y líneas de venta discriminadas por canal:
    online_flag = 1 -> Internet Sales
    online_flag = 0 -> Reseller Sales
    """
    canal = "Internet" if online_flag == 1 else "Reseller"
    logger.info(f"Extrayendo órdenes de venta canal {canal} (OnlineOrderFlag = {online_flag})...")
    
    header_query = f"""
        SELECT 
            salesorderid, salesordernumber, revisionnumber, orderdate, duedate, shipdate,
            status, onlineorderflag, customerid, salespersonid, territoryid,
            currencyrateid, subtotal, taxamt, freight, totaldue
        FROM sales.salesorderheader
        WHERE onlineorderflag = {online_flag};
    """
    df_headers = pd.read_sql_query(header_query, oltp_conn)
    
    detail_query = f"""
        SELECT 
            sod.salesorderdetailid, sod.salesorderid, sod.orderqty, sod.productid,
            sod.specialofferid, sod.unitprice, sod.unitpricediscount, sod.linetotal
        FROM sales.salesorderdetail sod
        JOIN sales.salesorderheader soh ON sod.salesorderid = soh.salesorderid
        WHERE soh.onlineorderflag = {online_flag};
    """
    df_details = pd.read_sql_query(detail_query, oltp_conn)
    return df_headers, df_details

def extract_sales_reasons(oltp_conn: Engine) -> tuple[pd.DataFrame, pd.DataFrame]:
    logger.info("Extrayendo motivos de venta...")
    reasons = pd.read_sql_query("SELECT salesreasonid, name, reasontype FROM sales.salesreason;", oltp_conn)
    header_reasons = pd.read_sql_query("SELECT salesorderid, salesreasonid FROM sales.salesorderheadersalesreason;", oltp_conn)
    return reasons, header_reasons

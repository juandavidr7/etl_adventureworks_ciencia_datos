-- ==============================================================================
-- DDL Bodega de Datos AdventureWorks (Data Marts Internet Sales & Reseller Sales)
-- Motor: PostgreSQL 16+
-- ==============================================================================

-- 1. Esquema Geografía y Territorio
CREATE TABLE IF NOT EXISTS dim_sales_territory (
    sales_territory_key SERIAL PRIMARY KEY,
    territory_alternate_key INT,
    territory_name VARCHAR(50),
    country_region_code VARCHAR(3),
    territory_group VARCHAR(50)
);

CREATE TABLE IF NOT EXISTS dim_geography (
    geography_key SERIAL PRIMARY KEY,
    city VARCHAR(50),
    state_province_code VARCHAR(5),
    state_province_name VARCHAR(50),
    country_region_code VARCHAR(3),
    country_region_name VARCHAR(50),
    postal_code VARCHAR(15),
    sales_territory_key INT REFERENCES dim_sales_territory(sales_territory_key)
);

-- 2. Jerarquía de Producto (Copo de Nieve)
CREATE TABLE IF NOT EXISTS dim_product_category (
    product_category_key SERIAL PRIMARY KEY,
    category_alternate_key INT,
    category_name VARCHAR(50) NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_product_subcategory (
    product_subcategory_key SERIAL PRIMARY KEY,
    subcategory_alternate_key INT,
    subcategory_name VARCHAR(50) NOT NULL,
    product_category_key INT REFERENCES dim_product_category(product_category_key)
);

CREATE TABLE IF NOT EXISTS dim_product (
    product_key SERIAL PRIMARY KEY,
    product_alternate_key VARCHAR(25),
    product_name VARCHAR(100) NOT NULL,
    standard_cost NUMERIC(15, 2),
    color VARCHAR(15),
    safety_stock_level INT,
    reorder_point INT,
    list_price NUMERIC(15, 2),
    size VARCHAR(50),
    product_line VARCHAR(10),
    class VARCHAR(10),
    style VARCHAR(10),
    model_name VARCHAR(50),
    start_date DATE,
    end_date DATE,
    status VARCHAR(15),
    product_subcategory_key INT REFERENCES dim_product_subcategory(product_subcategory_key)
);

-- 3. Dimensión Fecha
CREATE TABLE IF NOT EXISTS dim_date (
    date_key INT PRIMARY KEY, -- Formato YYYYMMDD
    full_date DATE NOT NULL,
    day_number_of_week INT,
    day_name_of_week VARCHAR(15),
    day_number_of_month INT,
    day_number_of_year INT,
    week_number_of_year INT,
    month_name VARCHAR(15),
    month_number_of_year INT,
    calendar_quarter INT,
    calendar_year INT,
    calendar_semester INT,
    is_weekend BOOLEAN
);

-- 4. Dimensiones Compartidas Auxiliares
CREATE TABLE IF NOT EXISTS dim_promotion (
    promotion_key SERIAL PRIMARY KEY,
    promotion_alternate_key INT,
    discount_pct NUMERIC(5, 4),
    english_promotion_name VARCHAR(255),
    english_promotion_type VARCHAR(50),
    english_promotion_category VARCHAR(50),
    start_date DATE,
    end_date DATE,
    min_qty INT,
    max_qty INT
);

CREATE TABLE IF NOT EXISTS dim_currency (
    currency_key SERIAL PRIMARY KEY,
    currency_alternate_key CHAR(3) NOT NULL,
    currency_name VARCHAR(50) NOT NULL
);

-- 5. Dimensiones Específicas por Canal
CREATE TABLE IF NOT EXISTS dim_customer (
    customer_key SERIAL PRIMARY KEY,
    customer_alternate_key VARCHAR(15),
    title VARCHAR(10),
    first_name VARCHAR(50),
    middle_name VARCHAR(50),
    last_name VARCHAR(50),
    birth_date DATE,
    marital_status CHAR(1),
    gender CHAR(1),
    email_address VARCHAR(100),
    yearly_income NUMERIC(15, 2),
    total_children INT,
    education VARCHAR(50),
    occupation VARCHAR(50),
    phone VARCHAR(25),
    date_first_purchase DATE,
    address_line1 VARCHAR(120),
    address_line2 VARCHAR(120),
    geography_key INT REFERENCES dim_geography(geography_key)
);

CREATE TABLE IF NOT EXISTS dim_reseller (
    reseller_key SERIAL PRIMARY KEY,
    reseller_alternate_key VARCHAR(15),
    reseller_name VARCHAR(100) NOT NULL,
    business_type VARCHAR(30),
    number_employees INT,
    order_frequency CHAR(1),
    annual_sales NUMERIC(15, 2),
    annual_revenue NUMERIC(15, 2),
    year_opened INT,
    phone VARCHAR(25),
    address_line1 VARCHAR(120),
    address_line2 VARCHAR(120),
    geography_key INT REFERENCES dim_geography(geography_key)
);

CREATE TABLE IF NOT EXISTS dim_employee (
    employee_key SERIAL PRIMARY KEY,
    employee_alternate_key INT,
    parent_employee_key INT,
    first_name VARCHAR(50) NOT NULL,
    last_name VARCHAR(50) NOT NULL,
    title VARCHAR(50),
    hire_date DATE,
    birth_date DATE,
    email_address VARCHAR(100),
    phone VARCHAR(25),
    department_name VARCHAR(50),
    sales_territory_key INT REFERENCES dim_sales_territory(sales_territory_key)
);

CREATE TABLE IF NOT EXISTS dim_sales_reason (
    sales_reason_key SERIAL PRIMARY KEY,
    sales_reason_alternate_key INT,
    sales_reason_name VARCHAR(50),
    sales_reason_reason_type VARCHAR(50)
);

-- 6. Tablas de Hechos (Fact Tables)
CREATE TABLE IF NOT EXISTS fact_internet_sales (
    product_key INT NOT NULL REFERENCES dim_product(product_key),
    order_date_key INT NOT NULL REFERENCES dim_date(date_key),
    due_date_key INT NOT NULL REFERENCES dim_date(date_key),
    ship_date_key INT NOT NULL REFERENCES dim_date(date_key),
    customer_key INT NOT NULL REFERENCES dim_customer(customer_key),
    promotion_key INT NOT NULL REFERENCES dim_promotion(promotion_key),
    currency_key INT NOT NULL REFERENCES dim_currency(currency_key),
    sales_territory_key INT NOT NULL REFERENCES dim_sales_territory(sales_territory_key),
    sales_order_number VARCHAR(25) NOT NULL,
    sales_order_line_number SMALLINT NOT NULL,
    revision_number SMALLINT,
    order_quantity SMALLINT NOT NULL,
    unit_price NUMERIC(15, 2) NOT NULL,
    extended_amount NUMERIC(15, 2) NOT NULL,
    unit_price_discount_pct NUMERIC(5, 4) NOT NULL,
    discount_amount NUMERIC(15, 2) NOT NULL,
    product_standard_cost NUMERIC(15, 2) NOT NULL,
    total_product_cost NUMERIC(15, 2) NOT NULL,
    sales_amount NUMERIC(15, 2) NOT NULL,
    tax_amt NUMERIC(15, 2) NOT NULL,
    freight NUMERIC(15, 2) NOT NULL,
    carrier_tracking_number VARCHAR(25),
    customer_po_number VARCHAR(25),
    order_date TIMESTAMP,
    due_date TIMESTAMP,
    ship_date TIMESTAMP,
    PRIMARY KEY (sales_order_number, sales_order_line_number)
);

CREATE TABLE IF NOT EXISTS fact_reseller_sales (
    product_key INT NOT NULL REFERENCES dim_product(product_key),
    order_date_key INT NOT NULL REFERENCES dim_date(date_key),
    due_date_key INT NOT NULL REFERENCES dim_date(date_key),
    ship_date_key INT NOT NULL REFERENCES dim_date(date_key),
    reseller_key INT NOT NULL REFERENCES dim_reseller(reseller_key),
    employee_key INT NOT NULL REFERENCES dim_employee(employee_key),
    promotion_key INT NOT NULL REFERENCES dim_promotion(promotion_key),
    currency_key INT NOT NULL REFERENCES dim_currency(currency_key),
    sales_territory_key INT NOT NULL REFERENCES dim_sales_territory(sales_territory_key),
    sales_order_number VARCHAR(25) NOT NULL,
    sales_order_line_number SMALLINT NOT NULL,
    revision_number SMALLINT,
    order_quantity SMALLINT NOT NULL,
    unit_price NUMERIC(15, 2) NOT NULL,
    extended_amount NUMERIC(15, 2) NOT NULL,
    unit_price_discount_pct NUMERIC(5, 4) NOT NULL,
    discount_amount NUMERIC(15, 2) NOT NULL,
    product_standard_cost NUMERIC(15, 2) NOT NULL,
    total_product_cost NUMERIC(15, 2) NOT NULL,
    sales_amount NUMERIC(15, 2) NOT NULL,
    tax_amt NUMERIC(15, 2) NOT NULL,
    freight NUMERIC(15, 2) NOT NULL,
    carrier_tracking_number VARCHAR(25),
    customer_po_number VARCHAR(25),
    order_date TIMESTAMP,
    due_date TIMESTAMP,
    ship_date TIMESTAMP,
    PRIMARY KEY (sales_order_number, sales_order_line_number)
);

CREATE TABLE IF NOT EXISTS fact_internet_sales_reason (
    sales_order_number VARCHAR(25) NOT NULL,
    sales_order_line_number SMALLINT NOT NULL,
    sales_reason_key INT NOT NULL REFERENCES dim_sales_reason(sales_reason_key),
    PRIMARY KEY (sales_order_number, sales_order_line_number, sales_reason_key)
);

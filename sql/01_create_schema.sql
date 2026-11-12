-- ==============================================================================
-- DDL Bodega de Datos AdventureWorks (Data Marts Internet Sales & Reseller Sales)
-- Motor: Microsoft SQL Server (T-SQL)
-- Base de Datos Destino: AdventureWorks_DW
-- ==============================================================================

-- 1. Dimensión Territorio de Ventas
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'DimSalesTerritory')
BEGIN
    CREATE TABLE DimSalesTerritory (
        SalesTerritoryKey INT IDENTITY(1,1) PRIMARY KEY,
        TerritoryAlternateKey INT NULL,
        TerritoryName NVARCHAR(50) NULL,
        CountryRegionCode NVARCHAR(3) NULL,
        TerritoryGroup NVARCHAR(50) NULL
    );
END;

-- 2. Dimensión Geografía
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'DimGeography')
BEGIN
    CREATE TABLE DimGeography (
        GeographyKey INT IDENTITY(1,1) PRIMARY KEY,
        City NVARCHAR(50) NULL,
        StateProvinceCode NVARCHAR(5) NULL,
        StateProvinceName NVARCHAR(50) NULL,
        CountryRegionCode NVARCHAR(3) NULL,
        CountryRegionName NVARCHAR(50) NULL,
        PostalCode NVARCHAR(15) NULL,
        SalesTerritoryKey INT NULL FOREIGN KEY REFERENCES DimSalesTerritory(SalesTerritoryKey)
    );
END;

-- 3. Jerarquía de Producto (Copo de Nieve / Snowflake)
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'DimProductCategory')
BEGIN
    CREATE TABLE DimProductCategory (
        ProductCategoryKey INT IDENTITY(1,1) PRIMARY KEY,
        CategoryAlternateKey INT NULL,
        CategoryName NVARCHAR(50) NOT NULL
    );
END;

IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'DimProductSubcategory')
BEGIN
    CREATE TABLE DimProductSubcategory (
        ProductSubcategoryKey INT IDENTITY(1,1) PRIMARY KEY,
        SubcategoryAlternateKey INT NULL,
        SubcategoryName NVARCHAR(50) NOT NULL,
        ProductCategoryKey INT NULL FOREIGN KEY REFERENCES DimProductCategory(ProductCategoryKey)
    );
END;

IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'DimProduct')
BEGIN
    CREATE TABLE DimProduct (
        ProductKey INT IDENTITY(1,1) PRIMARY KEY,
        ProductAlternateKey NVARCHAR(25) NULL,
        ProductName NVARCHAR(100) NOT NULL,
        StandardCost DECIMAL(15, 2) NULL,
        Color NVARCHAR(15) NULL,
        SafetyStockLevel SMALLINT NULL,
        ReorderPoint SMALLINT NULL,
        ListPrice DECIMAL(15, 2) NULL,
        Size NVARCHAR(50) NULL,
        ProductLine NVARCHAR(10) NULL,
        Class NVARCHAR(10) NULL,
        Style NVARCHAR(10) NULL,
        ModelName NVARCHAR(50) NULL,
        StartDate DATE NULL,
        EndDate DATE NULL,
        Status NVARCHAR(15) NULL,
        ProductSubcategoryKey INT NULL FOREIGN KEY REFERENCES DimProductSubcategory(ProductSubcategoryKey)
    );
END;

-- 4. Dimensión Fecha Calendario
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'DimDate')
BEGIN
    CREATE TABLE DimDate (
        DateKey INT PRIMARY KEY, -- Formato entero YYYYMMDD
        FullDate DATE NOT NULL,
        DayNumberOfWeek TINYINT NOT NULL,
        DayNameOfWeek NVARCHAR(15) NOT NULL,
        DayNumberOfMonth TINYINT NOT NULL,
        DayNumberOfYear SMALLINT NOT NULL,
        WeekNumberOfYear TINYINT NOT NULL,
        MonthName NVARCHAR(15) NOT NULL,
        MonthNumberOfYear TINYINT NOT NULL,
        CalendarQuarter TINYINT NOT NULL,
        CalendarYear SMALLINT NOT NULL,
        CalendarSemester TINYINT NOT NULL,
        IsWeekend BIT NOT NULL
    );
END;

-- 5. Dimensiones Compartidas Auxiliares
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'DimPromotion')
BEGIN
    CREATE TABLE DimPromotion (
        PromotionKey INT IDENTITY(1,1) PRIMARY KEY,
        PromotionAlternateKey INT NULL,
        DiscountPct DECIMAL(5, 4) NULL,
        EnglishPromotionName NVARCHAR(255) NULL,
        EnglishPromotionType NVARCHAR(50) NULL,
        EnglishPromotionCategory NVARCHAR(50) NULL,
        StartDate DATE NULL,
        EndDate DATE NULL,
        MinQty INT NULL,
        MaxQty INT NULL
    );
END;

IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'DimCurrency')
BEGIN
    CREATE TABLE DimCurrency (
        CurrencyKey INT IDENTITY(1,1) PRIMARY KEY,
        CurrencyAlternateKey NCHAR(3) NOT NULL,
        CurrencyName NVARCHAR(50) NOT NULL
    );
END;

-- 6. Dimensiones Específicas por Canal
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'DimCustomer')
BEGIN
    CREATE TABLE DimCustomer (
        CustomerKey INT IDENTITY(1,1) PRIMARY KEY,
        CustomerAlternateKey NVARCHAR(15) NULL,
        Title NVARCHAR(10) NULL,
        FirstName NVARCHAR(50) NULL,
        MiddleName NVARCHAR(50) NULL,
        LastName NVARCHAR(50) NULL,
        BirthDate DATE NULL,
        MaritalStatus NCHAR(1) NULL,
        Gender NCHAR(1) NULL,
        EmailAddress NVARCHAR(100) NULL,
        YearlyIncome DECIMAL(15, 2) NULL,
        TotalChildren TINYINT NULL,
        Education NVARCHAR(50) NULL,
        Occupation NVARCHAR(50) NULL,
        Phone NVARCHAR(25) NULL,
        DateFirstPurchase DATE NULL,
        AddressLine1 NVARCHAR(120) NULL,
        AddressLine2 NVARCHAR(120) NULL,
        GeographyKey INT NULL FOREIGN KEY REFERENCES DimGeography(GeographyKey)
    );
END;

IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'DimReseller')
BEGIN
    CREATE TABLE DimReseller (
        ResellerKey INT IDENTITY(1,1) PRIMARY KEY,
        ResellerAlternateKey NVARCHAR(15) NULL,
        ResellerName NVARCHAR(100) NOT NULL,
        BusinessType NVARCHAR(30) NULL,
        NumberEmployees INT NULL,
        OrderFrequency NCHAR(1) NULL,
        AnnualSales DECIMAL(15, 2) NULL,
        AnnualRevenue DECIMAL(15, 2) NULL,
        YearOpened INT NULL,
        Phone NVARCHAR(25) NULL,
        AddressLine1 NVARCHAR(120) NULL,
        AddressLine2 NVARCHAR(120) NULL,
        GeographyKey INT NULL FOREIGN KEY REFERENCES DimGeography(GeographyKey)
    );
END;

IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'DimEmployee')
BEGIN
    CREATE TABLE DimEmployee (
        EmployeeKey INT IDENTITY(1,1) PRIMARY KEY,
        EmployeeAlternateKey INT NULL,
        ParentEmployeeKey INT NULL,
        FirstName NVARCHAR(50) NOT NULL,
        LastName NVARCHAR(50) NOT NULL,
        Title NVARCHAR(50) NULL,
        HireDate DATE NULL,
        BirthDate DATE NULL,
        EmailAddress NVARCHAR(100) NULL,
        Phone NVARCHAR(25) NULL,
        DepartmentName NVARCHAR(50) NULL,
        SalesTerritoryKey INT NULL FOREIGN KEY REFERENCES DimSalesTerritory(SalesTerritoryKey)
    );
END;

IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'DimSalesReason')
BEGIN
    CREATE TABLE DimSalesReason (
        SalesReasonKey INT IDENTITY(1,1) PRIMARY KEY,
        SalesReasonAlternateKey INT NULL,
        SalesReasonName NVARCHAR(50) NULL,
        SalesReasonReasonType NVARCHAR(50) NULL
    );
END;

-- 7. Tablas de Hechos (Fact Tables)
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'FactInternetSales')
BEGIN
    CREATE TABLE FactInternetSales (
        ProductKey INT NOT NULL FOREIGN KEY REFERENCES DimProduct(ProductKey),
        OrderDateKey INT NOT NULL FOREIGN KEY REFERENCES DimDate(DateKey),
        DueDateKey INT NOT NULL FOREIGN KEY REFERENCES DimDate(DateKey),
        ShipDateKey INT NOT NULL FOREIGN KEY REFERENCES DimDate(DateKey),
        CustomerKey INT NOT NULL FOREIGN KEY REFERENCES DimCustomer(CustomerKey),
        PromotionKey INT NOT NULL FOREIGN KEY REFERENCES DimPromotion(PromotionKey),
        CurrencyKey INT NOT NULL FOREIGN KEY REFERENCES DimCurrency(CurrencyKey),
        SalesTerritoryKey INT NOT NULL FOREIGN KEY REFERENCES DimSalesTerritory(SalesTerritoryKey),
        SalesOrderNumber NVARCHAR(25) NOT NULL,
        SalesOrderLineNumber INT NOT NULL,
        RevisionNumber TINYINT NULL,
        OrderQuantity SMALLINT NOT NULL,
        UnitPrice DECIMAL(15, 2) NOT NULL,
        ExtendedAmount DECIMAL(15, 2) NOT NULL,
        UnitPriceDiscountPct DECIMAL(5, 4) NOT NULL,
        DiscountAmount DECIMAL(15, 2) NOT NULL,
        ProductStandardCost DECIMAL(15, 2) NOT NULL,
        TotalProductCost DECIMAL(15, 2) NOT NULL,
        SalesAmount DECIMAL(15, 2) NOT NULL,
        TaxAmt DECIMAL(15, 2) NOT NULL,
        Freight DECIMAL(15, 2) NOT NULL,
        CarrierTrackingNumber NVARCHAR(25) NULL,
        CustomerPONumber NVARCHAR(25) NULL,
        OrderDate DATETIME NULL,
        DueDate DATETIME NULL,
        ShipDate DATETIME NULL,
        CONSTRAINT PK_FactInternetSales PRIMARY KEY (SalesOrderNumber, SalesOrderLineNumber)
    );
END;

IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'FactResellerSales')
BEGIN
    CREATE TABLE FactResellerSales (
        ProductKey INT NOT NULL FOREIGN KEY REFERENCES DimProduct(ProductKey),
        OrderDateKey INT NOT NULL FOREIGN KEY REFERENCES DimDate(DateKey),
        DueDateKey INT NOT NULL FOREIGN KEY REFERENCES DimDate(DateKey),
        ShipDateKey INT NOT NULL FOREIGN KEY REFERENCES DimDate(DateKey),
        ResellerKey INT NOT NULL FOREIGN KEY REFERENCES DimReseller(ResellerKey),
        EmployeeKey INT NOT NULL FOREIGN KEY REFERENCES DimEmployee(EmployeeKey),
        PromotionKey INT NOT NULL FOREIGN KEY REFERENCES DimPromotion(PromotionKey),
        CurrencyKey INT NOT NULL FOREIGN KEY REFERENCES DimCurrency(CurrencyKey),
        SalesTerritoryKey INT NOT NULL FOREIGN KEY REFERENCES DimSalesTerritory(SalesTerritoryKey),
        SalesOrderNumber NVARCHAR(25) NOT NULL,
        SalesOrderLineNumber SMALLINT NOT NULL,
        RevisionNumber TINYINT NULL,
        OrderQuantity SMALLINT NOT NULL,
        UnitPrice DECIMAL(15, 2) NOT NULL,
        ExtendedAmount DECIMAL(15, 2) NOT NULL,
        UnitPriceDiscountPct DECIMAL(5, 4) NOT NULL,
        DiscountAmount DECIMAL(15, 2) NOT NULL,
        ProductStandardCost DECIMAL(15, 2) NOT NULL,
        TotalProductCost DECIMAL(15, 2) NOT NULL,
        SalesAmount DECIMAL(15, 2) NOT NULL,
        TaxAmt DECIMAL(15, 2) NOT NULL,
        Freight DECIMAL(15, 2) NOT NULL,
        CarrierTrackingNumber NVARCHAR(25) NULL,
        CustomerPONumber NVARCHAR(25) NULL,
        OrderDate DATETIME NULL,
        DueDate DATETIME NULL,
        ShipDate DATETIME NULL,
        CONSTRAINT PK_FactResellerSales PRIMARY KEY (SalesOrderNumber, SalesOrderLineNumber)
    );
END;

IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'FactInternetSalesReason')
BEGIN
    CREATE TABLE FactInternetSalesReason (
        SalesOrderNumber NVARCHAR(25) NOT NULL,
        SalesOrderLineNumber SMALLINT NOT NULL,
        SalesReasonKey INT NOT NULL FOREIGN KEY REFERENCES DimSalesReason(SalesReasonKey),
        CONSTRAINT PK_FactInternetSalesReason PRIMARY KEY (SalesOrderNumber, SalesOrderLineNumber, SalesReasonKey)
    );
END;

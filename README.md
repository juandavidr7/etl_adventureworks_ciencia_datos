# Herramienta ETL — Data Marts de Ventas AdventureWorks
**Asignatura:** Ciencia de Datos

Herramienta ETL modular desarrollada en Python (`pandas`, `sqlalchemy`, `pyodbc`) para extraer datos operacionales de **AdventureWorks2025 (OLTP)** y construir los Data Marts de **Ventas por Internet (*Internet Sales*)** y **Ventas por Revendedores (*Reseller Sales*)** en **AdventureWorks_DW (OLAP)** sobre **Microsoft SQL Server**.

---

## 📌 Modelo Dimensional (Respuestas Clave)

### 1. Dimensiones que participan
El modelo sigue un esquema en **Constelación de Hechos (*Fact Constellation*)** bajo la metodología de Ralph Kimball:

* **Dimensiones Conformadas (Compartidas entre ambos canales):**
  * `DimDate`: Calendario pregenerado con 3 roles (*Role-Playing*): `OrderDateKey`, `DueDateKey` y `ShipDateKey`.
  * `DimProduct`: Jerarquía en copo de nieve (*Snowflake*): `DimProduct` ← `DimProductSubcategory` ← `DimProductCategory`.
  * `DimSalesTerritory` y `DimGeography`: Estructura comercial y localización geográfica.
  * `DimPromotion`: Catálogo de promociones y ofertas (`Sales.SpecialOffer`).
  * `DimCurrency`: Catálogo de monedas internacionales (`Sales.Currency`).
* **Dimensiones Específicas por Canal:**
  * **Internet Sales:** `DimCustomer` (clientes B2C) y `DimSalesReason` (motivos de compra).
  * **Reseller Sales:** `DimReseller` (tiendas mayoristas B2B) y `DimEmployee` (vendedores asignados).
* **Dimensión Degenerada:** `SalesOrderNumber` (número de orden almacenado directamente en las tablas de hechos).

### 2. Nivel de granularidad de los datos
* **Tablas de hechos principales (`FactInternetSales` y `FactResellerSales`):** **Una línea individual facturada dentro de una orden de pedido**, identificada de forma única por `(SalesOrderNumber, SalesOrderLineNumber)` (proveniente de `SalesOrderID` + `SalesOrderDetailID`).
  * Discriminante de canal en `Sales.SalesOrderHeader`: `OnlineOrderFlag = 1` para Internet Sales y `OnlineOrderFlag = 0` para Reseller Sales.
* **Tabla de hechos sin hechos (`FactInternetSalesReason`):** Asociación individual entre una línea de orden web y un motivo de compra: `(SalesOrderNumber, SalesOrderLineNumber, SalesReasonKey)`.

### 3. Indicadores (Medidas) de cada tabla de hechos
* **Medidas Aditivas (sumables en cualquier dimensión):**
  * `OrderQuantity`: Unidades vendidas.
  * `ExtendedAmount`: Monto bruto (`OrderQuantity * UnitPrice`).
  * `DiscountAmount`: Descuento total (`ExtendedAmount * UnitPriceDiscountPct`).
  * `SalesAmount`: Monto neto de venta (`ExtendedAmount - DiscountAmount`).
  * `TotalProductCost`: Costo total (`OrderQuantity * ProductStandardCost`).
  * `TaxAmt`: Impuesto prorrateado por línea según proporción de `LineTotal / SubTotal`.
  * `Freight`: Flete prorrateado por línea según proporción de `LineTotal / SubTotal`.
* **Medidas No Aditivas (requieren promedios o ponderación):**
  * `UnitPrice`: Precio unitario facturado.
  * `ProductStandardCost`: Costo estándar unitario vigente.
  * `UnitPriceDiscountPct`: Porcentaje de descuento aplicado.
* **Indicadores Derivados (BI):**
  * `GrossMargin`: `SalesAmount - TotalProductCost`.
  * `GrossMarginPct`: `(GrossMargin / SalesAmount) * 100`.
* **`FactInternetSalesReason`:** Tabla sin medidas numéricas (*factless*); su indicador analítico es el conteo de órdenes/líneas asociadas por motivo.

---

## 📁 Estructura del Repositorio

```text
etl_adventureworks_ciencia_datos/
├── .gitignore                  # Excluye credenciales locales (config.yml, .env) y caché
├── config.example.yml          # Plantilla de conexión (SQL Server -> SQL Server)
├── requirements.txt            # Dependencias Python (pandas, sqlalchemy, pyodbc, pyyaml)
├── main.py                     # Orquestador del flujo completo Extract -> Transform -> Load
│
├── etl/                        # Módulos del pipeline ETL
│   ├── __init__.py
│   ├── extract.py              # Consultas SQL sobre AdventureWorks2025 (Sales, Production, Person, HR)
│   ├── transform.py            # Generación de DimDate, mapeo de claves subrogadas y medidas
│   ├── load.py                 # Inserción masiva en AdventureWorks_DW validando columnas destino
│   └── utils_etl.py            # Conexión ODBC (Windows Auth) e inicialización del esquema
│
├── sql/                        # Scripts T-SQL
│   └── 01_create_schema.sql    # Creación de las 15 tablas del Data Warehouse en SQL Server
│
└── docs/
    ├── DOCUMENTACION_TECNICA.md# Documentación detallada de dimensiones, hechos y arquitectura
    └── informe_etl.tex         # Informe técnico formal en LaTeX (listo para compilar a PDF)
```

---

## 🚀 Instalación y Ejecución

### 1. Requisitos previos
* **Microsoft SQL Server** en ejecución con la base operacional **`AdventureWorks2025`** restaurada.
* **ODBC Driver 18 for SQL Server** instalado.
* **Python 3.11+**.

### 2. Clonar e instalar dependencias
```powershell
git clone https://github.com/juandavidr7/etl_adventureworks_ciencia_datos.git
cd etl_adventureworks_ciencia_datos
py -3.11 -m pip install -r requirements.txt
```

### 3. Crear la base destino y configurar credenciales
1. En **SSMS**, crea la base de datos destino (y opcionalmente ejecuta `sql/01_create_schema.sql`, aunque `main.py` también crea las tablas si no existen):
   ```sql
   CREATE DATABASE AdventureWorks_DW;
   ```
2. Copia la plantilla de configuración y ajústala si tu instancia o autenticación difiere:
   ```powershell
   Copy-Item config.example.yml config.yml
   ```
   Por defecto usa autenticación integrada de Windows (`trusted_connection: true`) contra `localhost:1433`.

### 4. Ejecutar el Pipeline ETL
```powershell
py -3.11 main.py
```

---

## ✅ Validación de Carga en SQL Server

Resultados verificados en `AdventureWorks_DW` tras la ejecución completa del pipeline:

| Tabla | Rol | Registros cargados | Unidades vendidas |
| :--- | :--- | ---: | ---: |
| `FactInternetSales` | Hechos — Ventas por Internet | 60,398 | 60,398 |
| `FactResellerSales` | Hechos — Ventas por Revendedores | 60,919 | 214,516 |
| `FactInternetSalesReason` | Hechos sin hechos — Motivos web | 64,515 | — |
| `DimDate` | Dimensión tiempo (2011–2025) | 5,479 | — |
| `DimProduct` | Dimensión producto | 504 | — |
| `DimCustomer` | Dimensión clientes B2C | 19,119 | — |
| `DimReseller` | Dimensión revendedores B2B | 1,336 | — |
| `DimEmployee` | Dimensión empleados | 290 | — |

# Herramienta ETL — Data Marts de Ventas AdventureWorks
**Asignatura:** Ciencia de Datos

Herramienta ETL modular desarrollada en Python (`pandas`, `SQLAlchemy`, `pyodbc`) para extraer datos operacionales de **AdventureWorks2025** y cargar los Data Marts de **Ventas por Internet (*Internet Sales*)** y **Ventas por Revendedores (*Reseller Sales*)** en la bodega de datos **AdventureWorks_DW** sobre **Microsoft SQL Server**.

---

## 📌 Modelo Dimensional (Respuestas Clave)

### 1. Dimensiones que participan
El modelo forma una **Constelación de Hechos** siguiendo la metodología de Ralph Kimball:

* **Dimensiones Conformadas (compartidas entre ambos canales):**
  * `DimDate`: Calendario prellenado (2011–2025) conectado con tres roles de fecha: `OrderDateKey`, `DueDateKey` y `ShipDateKey`.
  * `DimProduct`: Jerarquía en **copo de nieve** dividida en `DimProduct` ← `DimProductSubcategory` ← `DimProductCategory`.
  * `DimSalesTerritory` y `DimGeography`: Regiones comerciales, países, estados y ciudades.
  * `DimPromotion`: Catálogo de promociones y descuentos (`Sales.SpecialOffer`).
  * `DimCurrency`: Catálogo de monedas internacionales (`Sales.Currency`).
* **Dimensiones Específicas por Canal:**
  * **Ventas por Internet:** `DimCustomer` (clientes particulares) y `DimSalesReason` (motivos de compra).
  * **Ventas por Revendedores:** `DimReseller` (tiendas mayoristas) y `DimEmployee` (empleados y vendedores).
* **Dimensión Degenerada:** `SalesOrderNumber` (número de orden guardado directamente en las tablas de hechos).

### 2. Nivel de granularidad de los datos
* **Tablas de hechos principales (`FactInternetSales` y `FactResellerSales`):** **Una línea individual facturada dentro de una orden de pedido**, identificada por `(SalesOrderNumber, SalesOrderLineNumber)` (proveniente de `SalesOrderNumber` y `SalesOrderDetailID`).
  * Separación de canales por `OnlineOrderFlag` en `Sales.SalesOrderHeader`: `1` para ventas por internet y `0` para ventas por revendedores.
* **Tabla de hechos sin hechos (`FactInternetSalesReason`):** Cada combinación entre una línea de orden por internet y un motivo de compra: `(SalesOrderNumber, SalesOrderLineNumber, SalesReasonKey)`.

### 3. Indicadores (Medidas) de cada tabla de hechos
* **Hechos Aditivos (se pueden sumar por todas las dimensiones):**
  * `OrderQuantity`: Cantidad de unidades ordenadas.
  * `ExtendedAmount`: Monto extendido (`OrderQuantity * UnitPrice`).
  * `DiscountAmount`: Valor del descuento (`ExtendedAmount * UnitPriceDiscountPct`).
  * `SalesAmount`: Valor neto de la venta (`ExtendedAmount - DiscountAmount`).
  * `TotalProductCost`: Costo total (`OrderQuantity * ProductStandardCost`).
  * `TaxAmt`: Impuesto repartido por línea según `LineTotal / SubTotal`.
  * `Freight`: Costo de envío repartido por línea según `LineTotal / SubTotal`.
* **Hechos No Aditivos (precios y porcentajes que no se deben sumar directamente):**
  * `UnitPrice`: Precio unitario de la venta.
  * `ProductStandardCost`: Costo estándar unitario del producto.
  * `UnitPriceDiscountPct`: Porcentaje de descuento por unidad.
* **Indicadores Derivados:** Margen bruto (`SalesAmount - TotalProductCost`) y porcentaje de margen (`(Margen / SalesAmount) * 100`).
* **`FactInternetSalesReason`:** Tabla de hechos sin hechos; no guarda columnas de medidas numéricas y sirve para contar cuántas compras tuvieron cada motivo.

---

## 📁 Estructura del Repositorio

```text
etl_adventureworks_ciencia_datos/
├── .gitignore                  # Excluye credenciales locales (config.yml, .env) y caché
├── config.example.yml          # Plantilla de conexión (SQL Server -> SQL Server)
├── requirements.txt            # Dependencias Python (pandas, sqlalchemy, pyodbc, pyyaml)
├── main.py                     # Archivo principal que coordina el proceso ETL
│
├── etl/                        # Módulos del proceso ETL
│   ├── __init__.py
│   ├── extract.py              # Consultas SQL sobre AdventureWorks2025
│   ├── transform.py            # Generación de DimDate, claves suplentes, XML y medidas
│   ├── load.py                 # Carga de tablas en AdventureWorks_DW
│   └── utils_etl.py            # Conexión a SQL Server e inicialización de tablas
│
├── sql/                        # Scripts SQL
│   └── 01_create_schema.sql    # Creación de las 15 tablas en AdventureWorks_DW
│
└── docs/
    ├── DOCUMENTACION_TECNICA.md# Documentación detallada de dimensiones, hechos y carga
    └── informe_etl.tex         # Informe técnico formal en LaTeX para compilar a PDF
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
1. En **SSMS**, crea la base de datos destino:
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

## ✅ Verificación de Carga en SQL Server

Resultados comprobados en `AdventureWorks_DW` tras ejecutar el ETL:

| Tabla | Función | Registros cargados | Unidades vendidas |
| :--- | :--- | ---: | ---: |
| `FactInternetSales` | Hechos — Ventas por Internet | 60,398 | 60,398 |
| `FactResellerSales` | Hechos — Ventas por Revendedores | 60,919 | 214,516 |
| `FactInternetSalesReason` | Hechos sin hechos — Motivos web | 64,515 | — |
| `DimDate` | Dimensión fecha (2011–2025) | 5,479 | — |
| `DimProduct` | Dimensión producto | 504 | — |
| `DimCustomer` | Dimensión clientes | 19,119 | — |
| `DimReseller` | Dimensión revendedores | 1,336 | — |
| `DimEmployee` | Dimensión empleados | 290 | — |

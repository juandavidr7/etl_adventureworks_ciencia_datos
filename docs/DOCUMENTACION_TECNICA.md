# Documentación Técnica: Herramienta ETL y Modelo Dimensional
## Data Marts de Ventas por Internet (Internet Sales) y Ventas por Revendedores (Reseller Sales)
**Asignatura:** Ciencia de Datos  
**Estudiantes:** Juan David Rincón López, Miguel Angel Castillo, Daniel Andrade Reyes  
**Avance:** 50% (Herramienta ETL y Documentación de Dimensiones y Hechos)  
**Motor de Bases de Datos:** Microsoft SQL Server (OLTP: `AdventureWorks2025` $\longrightarrow$ OLAP: `AdventureWorks_DW`)

---

## 1. Introducción y Enfoque Metodológico

El presente proyecto implementa una herramienta de Extracción, Transformación y Carga (ETL) programada en Python, diseñada para extraer los datos de la base de datos operacional de **AdventureWorks (OLTP)** y poblar un Data Warehouse dimensional en **Microsoft SQL Server (OLAP)** enfocado en dos procesos centrales de negocio:
1. **Ventas por Internet (*Internet Sales*):** Comercialización minorista B2C directo al consumidor final.
2. **Ventas por Revendedores (*Reseller Sales*):** Comercialización mayorista B2B a través de distribuidores y tiendas intermediarias.

El diseño sigue rigurosamente el ciclo de vida dimensional de **Ralph Kimball** y la arquitectura en **Constelación de Hechos (*Fact Constellation*)**, asegurando la interoperabilidad de las métricas mediante **dimensiones conformadas**.

---

## 2. Matriz de Bus del Modelo de Ventas

| Data Mart / Proceso de Negocio | DimDate | DimProduct | DimSalesTerritory | DimGeography | DimPromotion | DimCurrency | DimCustomer | DimReseller | DimEmployee | DimSalesReason |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Ventas por Internet** (`FactInternetSales`) | **X** | **X** | **X** | **X** | **X** | **X** | **X** | | | **X\*** |
| **Ventas por Revendedores** (`FactResellerSales`) | **X** | **X** | **X** | **X** | **X** | **X** | | **X** | **X** | |

*\* Vinculada mediante la tabla de hechos sin hechos `FactInternetSalesReason`.*

---

## 3. Dimensiones que Participan en el Modelo

### 3.1. Dimensiones Conformadas Compartidas
* **`DimDate`**: Dimensión de tiempo con granularidad de día calendario precalculada (2011 a 2025). Juega tres roles (*Role-Playing Dimension*) simultáneos en las tablas de hechos:
  * `OrderDateKey`: Fecha de expedición del pedido.
  * `DueDateKey`: Fecha de vencimiento o entrega programada.
  * `ShipDateKey`: Fecha real de despacho/envío.
* **`DimProduct` (Esquema Copo de Nieve / *Snowflake*)**: Descompuesta en tres niveles jerárquicos normalizados para auditoría de categorías y subcategorías:
  $$\text{DimProduct} \;\longleftarrow\; \text{DimProductSubcategory} \;\longleftarrow\; \text{DimProductCategory}$$
  Gestiona historial mediante técnicas de dimensiones lentamente cambiantes (**SCD Tipo 2**) con atributos `StartDate`, `EndDate` y `Status`.
* **`DimSalesTerritory`**: Estructura territorial de ventas (Grupo continental, País y Región comercial).
* **`DimGeography`**: Normaliza la localización física (Ciudad, Departamento/Estado, Código Postal y País), vinculando revendedores y clientes.
* **`DimPromotion`**: Registra descuentos estacionales, promociones de volumen y ofertas (`DiscountPct`, tipo de promoción y vigencia).
* **`DimCurrency`**: Catálogo de monedas de transacción internacional.

### 3.2. Dimensiones Específicas por Canal
* **`DimCustomer` (Exclusiva de Internet Sales)**: Perfil sociodemográfico del cliente particular (nombre, género, fecha de nacimiento, estado civil, ingresos estimados y nivel educativo) construido a partir de la desnormalización de las tablas del esquema `Person`.
* **`DimReseller` (Exclusiva de Reseller Sales)**: Registro de empresas y tiendas distribuidoras mayoristas (tipo de negocio, número de empleados y volumen de ventas anuales).
* **`DimEmployee` (Exclusiva de Reseller Sales)**: Empleados del departamento de ventas asignados a órdenes comerciales, incorporando jerarquía organizacional.
* **`DimSalesReason` (Internet Sales)**: Catálogo de justificaciones de compra (precio, recomendación, publicidad, calidad).

### 3.3. Dimensión Degenerada
* **`SalesOrderNumber`**: Número de factura u orden de compra. No reside en una tabla dimensional independiente sino directamente como atributo de contexto y clave primaria compuesta en las tablas de hechos.

---

## 4. Nivel de Granularidad de los Datos

* **`FactInternetSales` y `FactResellerSales`**:
  * **Nivel atómico**: **Una línea individual facturada dentro de una orden de pedido** (*Sales Order Line Item*).
  * **Clave de Granularidad**: Par compuesto degenerado `(SalesOrderNumber, SalesOrderLineNumber)` originado desde `(SalesOrderID, SalesOrderDetailID)` en el sistema OLTP.
* **`FactInternetSalesReason`**:
  * **Nivel atómico**: **La asociación individual entre una línea de orden de internet y un motivo comercial de compra**.
  * Clave compuesta: `(SalesOrderNumber, SalesOrderLineNumber, SalesReasonKey)`.

---

## 5. Indicadores y Medidas de las Tablas de Hechos

### 5.1. Medidas Aditivas
Se pueden agregar y sumar a través de cualquier dimensión (tiempo, cliente, geografía o producto):

1. **`OrderQuantity`**: Unidades físicas ordenadas del producto.
2. **`ExtendedAmount`**: Importe bruto de venta:
   $$\text{ExtendedAmount} = \text{OrderQuantity} \times \text{UnitPrice}$$
3. **`DiscountAmount`**: Valor monetario total del descuento concedido:
   $$\text{DiscountAmount} = \text{ExtendedAmount} \times \text{UnitPriceDiscountPct}$$
4. **`SalesAmount`**: Monto neto comercial facturado:
   $$\text{SalesAmount} = \text{ExtendedAmount} - \text{DiscountAmount}$$
5. **`TotalProductCost`**: Costo de adquisición o fabricación:
   $$\text{TotalProductCost} = \text{OrderQuantity} \times \text{ProductStandardCost}$$
6. **`TaxAmt`**: Impuesto proporcional prorrateado por línea según el peso del `LineTotal`:
   $$\text{TaxAmt}_{\text{línea}} = \text{TaxAmt}_{\text{cabecera}} \times \left(\frac{\text{LineTotal}}{\text{SubTotal}}\right)$$
7. **`Freight`**: Flete de transporte prorrateado por línea:
   $$\text{Freight}_{\text{línea}} = \text{Freight}_{\text{cabecera}} \times \left(\frac{\text{LineTotal}}{\text{SubTotal}}\right)$$

### 5.2. Medidas No Aditivas / Semi-Aditivas y Atributos Numéricos
No deben sumarse directamente; requieren cálculo ponderado o funciones `AVG`, `MIN`, `MAX`:
* **`UnitPrice`**: Precio unitario de lista pactado en la transacción.
* **`ProductStandardCost`**: Costo estándar unitario del producto al momento de la venta.
* **`UnitPriceDiscountPct`**: Porcentaje unitario de rebaja ($0.00$ a $1.00$).

### 5.3. Indicadores Derivados para Inteligencia de Negocios
* **Margen Bruto (*Gross Margin*)**: $\text{GrossMargin} = \text{SalesAmount} - \text{TotalProductCost}$
* **Porcentaje de Margen (*Gross Margin %*)**: $\text{GrossMarginPct} = \frac{\text{SalesAmount} - \text{TotalProductCost}}{\text{SalesAmount}} \times 100\%$
* **Ticket Promedio por Orden**: $\text{AOV} = \frac{\sum \text{SalesAmount}}{\text{COUNT}(\text{DISTINCT } \text{SalesOrderNumber})}$

### 5.4. `FactInternetSalesReason` (*Factless Fact Table*)
No contiene columnas numéricas. Su función analítica es servir de puente relacional para la métrica de recuento de frecuencia:
$$\text{FrecuenciaMotivo} = \text{COUNT}(\text{DISTINCT } \text{SalesOrderNumber})$$

---

## 6. Arquitectura del Pipeline ETL en Python

El paquete se organiza en módulos desacoplados:
* `etl/extract.py`: Consultas parametrizadas sobre `AdventureWorks2025` (OLTP) en SQL Server (incluyendo tasas de cambio de `Sales.CurrencyRate`, direcciones de `Person.Address` y columnas XML `Demographics`).
* `etl/transform.py`: Generación de `DimDate`, decodificación de encuestas XML (`IndividualSurvey` y `StoreSurvey`), mapeo geográfico hacia `DimGeography`, resolución de claves sustitutas (*Surrogate Keys*) y cálculo de métricas financieras con Pandas.
* `etl/load.py`: Cargas masivas en `AdventureWorks_DW` (OLAP) validando columnas destino contra SQL Server mediante SQLAlchemy con `fast_executemany=True`.
* `etl/utils_etl.py`: Conexiones ODBC nativas con autenticación integrada de Windows e inicialización de DDL (`sql/01_create_schema.sql`).

---

## 7. Resultados de Validación en SQL Server

* **`FactInternetSales`:** `60,398` líneas (`27,659` órdenes, `60,398` unidades, `$29,358,677.89` netos en 6 divisas reales).
* **`FactResellerSales`:** `60,919` líneas (`3,806` órdenes, `214,516` unidades, `$80,487,295.36` netos entre `635` revendedores activos y `17` vendedores en 5 divisas reales).
* **`FactInternetSalesReason`:** `64,515` registros asociados a 7 motivos comerciales.
* **Informe formal en LaTeX:** Disponible en [`docs/informe_etl.tex`](informe_etl.tex).

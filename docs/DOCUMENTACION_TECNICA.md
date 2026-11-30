# Documentación Técnica: Herramienta ETL y Modelo Dimensional
## Data Marts de Ventas por Internet y Ventas por Revendedores
**Asignatura:** Ciencia de Datos  
**Estudiantes:** Juan David Rincón López, Miguel Angel Castillo, Daniel Andrade Reyes  
**Avance:** 50% (Herramienta ETL y Documentación de Dimensiones y Hechos)  
**Motor de Bases de Datos:** Microsoft SQL Server (`AdventureWorks2025` $\longrightarrow$ `AdventureWorks_DW`)

---

## 1. Introducción y Enfoque Metodológico

Este documento describe la herramienta de Extracción, Transformación y Carga (ETL) desarrollada en Python para pasar los datos desde la base de datos operacional **AdventureWorks2025** hacia la bodega de datos **AdventureWorks_DW** en **Microsoft SQL Server**, cubriendo dos procesos de negocio:
1. **Ventas por Internet (*Internet Sales*):** Venta minorista en línea directa a clientes particulares.
2. **Ventas por Revendedores (*Reseller Sales*):** Venta mayorista a tiendas distribuidoras gestionadas por vendedores.

El diseño sigue la metodología de 4 pasos de **Ralph Kimball** y se organiza en una **Constelación de Hechos**, conectando ambos procesos mediante **dimensiones conformadas**.

---

## 2. Matriz de Bus del Modelo de Ventas

| Proceso / Tabla de Hechos | DimDate | DimProduct | DimSalesTerritory | DimGeography | DimPromotion | DimCurrency | DimCustomer | DimReseller | DimEmployee | DimSalesReason |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Ventas por Internet** (`FactInternetSales`) | **X** | **X** | **X** | **X** | **X** | **X** | **X** | | | |
| **Ventas por Revendedores** (`FactResellerSales`) | **X** | **X** | **X** | **X** | **X** | **X** | | **X** | **X** | |
| **Motivos de Venta Web** (`FactInternetSalesReason`) | | | | | | | | | | **X** |

---

## 3. Dimensiones que Participan en el Modelo

### 3.1. Dimensiones Conformadas Compartidas
* **`DimDate` (Múltiples roles de fecha):** Tabla prellenada con todos los días calendario desde 2011 hasta 2025 (5.479 días). Una misma tabla se conecta tres veces a las ventas:
  * `OrderDateKey`: Fecha en que se hace el pedido.
  * `DueDateKey`: Fecha límite de entrega o pago.
  * `ShipDateKey`: Fecha en que se despacha el pedido.
* **`DimProduct` y jerarquía en copo de nieve:** Dividida en tres tablas:
  $$\text{DimProduct} \;\longleftarrow\; \text{DimProductSubcategory} \;\longleftarrow\; \text{DimProductCategory}$$
  Incluye las columnas `StartDate`, `EndDate` y `Status` para manejar el historial de cambios en dimensiones que cambian lentamente (Tipo 2).
* **`DimSalesTerritory` y `DimGeography`:** `DimSalesTerritory` organiza las ventas por región, país y grupo; `DimGeography` guarda las 683 ubicaciones únicas de ciudad, estado o provincia y código postal para ubicar clientes y tiendas.
* **`DimPromotion`:** Catálogo de ofertas y descuentos (`DiscountPct`, tipo, categoría y vigencia).
* **`DimCurrency`:** Catálogo de 105 monedas internacionales.

### 3.2. Dimensiones Específicas por Canal
* **`DimCustomer` (Ventas por Internet):** Guarda los datos de los 19.119 clientes particulares: nombre, correo, teléfono, dirección y datos de encuesta (`BirthDate`, `DateFirstPurchase`, `MaritalStatus`, `Gender`, `TotalChildren`, `Education`, `Occupation`, `YearlyIncome`).
* **`DimReseller` (Ventas por Revendedores):** Guarda las 1.336 cuentas comerciales asociadas a 701 tiendas mayoristas: nombre, tipo de negocio (`BusinessType`), número de empleados, ventas e ingresos anuales, año de apertura, teléfono y dirección.
* **`DimEmployee` (Ventas por Revendedores):** Guarda los 290 empleados con cargo, departamento, correo, teléfono, fechas de nacimiento/contratación y territorio comercial asignado (`SalesTerritoryKey`).
* **`DimSalesReason` (Ventas por Internet):** Catálogo de los 10 motivos de compra (por precio, promoción, reseña, calidad, etc.).

### 3.3. Dimensión Degenerada
* **`SalesOrderNumber`:** Número de pedido o factura que agrupa los productos de una misma compra, guardado directamente en las tablas de hechos sin tener una tabla de dimensión propia.

---

## 4. Nivel de Granularidad de los Datos

* **`FactInternetSales` y `FactResellerSales`:**
  * **Nivel de detalle:** **Una línea individual facturada dentro de una orden de pedido**.
  * **Clave primaria compuesta:** `(SalesOrderNumber, SalesOrderLineNumber)`, tomada de `SalesOrderNumber` y `SalesOrderDetailID` en `AdventureWorks2025`.
  * **Separación de canales:** `OnlineOrderFlag = 1` va a `FactInternetSales` y `OnlineOrderFlag = 0` va a `FactResellerSales`.
* **`FactInternetSalesReason` (Tabla de hechos sin hechos):**
  * **Nivel de detalle:** **Cada combinación entre una línea de orden por internet y un motivo de compra**, identificada por `(SalesOrderNumber, SalesOrderLineNumber, SalesReasonKey)`.

---

## 5. Indicadores y Medidas de las Tablas de Hechos

### 5.1. Hechos Aditivos (se pueden sumar por todas las dimensiones)
1. **`OrderQuantity`:** Cantidad ordenada en la línea de venta.
2. **`ExtendedAmount`:** Monto extendido antes de descuento:
   $$\text{ExtendedAmount} = \text{OrderQuantity} \times \text{UnitPrice}$$
3. **`DiscountAmount`:** Descuento aplicado en la línea:
   $$\text{DiscountAmount} = \text{ExtendedAmount} \times \text{UnitPriceDiscountPct}$$
4. **`SalesAmount`:** Valor neto de la venta:
   $$\text{SalesAmount} = \text{ExtendedAmount} - \text{DiscountAmount}$$
5. **`TotalProductCost`:** Costo total del producto vendido:
   $$\text{TotalProductCost} = \text{OrderQuantity} \times \text{ProductStandardCost}$$
6. **`TaxAmt` y `Freight`:** Impuestos y costo de envío repartidos desde el encabezado de la orden entre sus líneas según el peso de cada línea:
   $$\text{TaxAmt}_{\text{línea}} = \text{TaxAmt}_{\text{orden}} \times \left(\frac{\text{LineTotal}}{\text{SubTotal}}\right), \qquad \text{Freight}_{\text{línea}} = \text{Freight}_{\text{orden}} \times \left(\frac{\text{LineTotal}}{\text{SubTotal}}\right)$$

### 5.2. Hechos No Aditivos (no se deben sumar directamente)
Precios unitarios y porcentajes que deben analizarse con promedios, mínimos o máximos:
* **`UnitPrice`:** Precio unitario de la venta.
* **`ProductStandardCost`:** Costo estándar unitario del producto.
* **`UnitPriceDiscountPct`:** Porcentaje de descuento por unidad.

### 5.3. Indicadores Derivados y Conteo de Motivos
* **Margen bruto:** $\text{SalesAmount} - \text{TotalProductCost}$
* **Porcentaje de margen:** $\frac{\text{SalesAmount} - \text{TotalProductCost}}{\text{SalesAmount}} \times 100\%$
* **`FactInternetSalesReason`:** Al ser una tabla de hechos sin hechos, no tiene columnas de medidas numéricas; sirve para contar cuántas órdenes o líneas tuvieron cada motivo de compra.

---

## 6. Estructura del Programa ETL en Python

* `sql/01_create_schema.sql`: Script SQL que crea las 12 dimensiones y 3 tablas de hechos en `AdventureWorks_DW`.
* `etl/utils_etl.py`: Abre las conexiones a SQL Server con autenticación de Windows y verifica el esquema destino.
* `etl/extract.py`: Extrae las tablas operacionales de `AdventureWorks2025` (incluyendo monedas desde `Sales.CurrencyRate`, direcciones de `Person.Address` y columnas XML `Demographics`).
* `etl/transform.py`: Genera `DimDate`, lee las encuestas XML, conecta `DimGeography` y las claves suplentes, y calcula las medidas por línea.
* `etl/load.py`: Inserta los datos en `AdventureWorks_DW` revisando las columnas válidas de cada tabla destino.
* `main.py`: Coordina la carga ordenada (primero dimensiones, luego hechos).

---

## 7. Resultados Verificados en SQL Server

* **`FactInternetSales`:** `60,398` líneas (`27,659` órdenes, `60,398` unidades, `$29,358,677.89` netos en 6 monedas reales).
* **`FactResellerSales`:** `60,919` líneas (`3,806` órdenes, `214,516` unidades, `$80,487,295.36` netos entre `635` tiendas activas y `17` vendedores en 5 monedas reales).
* **`FactInternetSalesReason`:** `64,515` registros asociados a 7 motivos de compra.
* **Informe formal en LaTeX:** Disponible en [`docs/informe_etl.tex`](informe_etl.tex).

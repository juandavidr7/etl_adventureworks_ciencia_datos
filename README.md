# Herramienta ETL - Data Marts de Ventas AdventureWorks
## Entrega del 50% (Noviembre 18) - Bases de Datos Avanzadas

Este repositorio contiene la herramienta ETL modular desarrollada en Python para la extracción, transformación y carga de los Data Marts de **Ventas por Internet (*Internet Sales*)** y **Ventas por Revendedores (*Reseller Sales*)** desde la base de datos operacional AdventureWorks (OLTP) hacia un Data Warehouse dimensional en PostgreSQL (OLAP).

---

## 📌 Respuestas Clave de la Entrega

### 1. ¿Cuáles son las dimensiones que participan?
* **Dimensiones Conformadas (Compartidas)**:
  * `DimDate`: Dimensión de tiempo con 3 roles (*Role-Playing*): `OrderDateKey`, `DueDateKey`, `ShipDateKey`.
  * `DimProduct`: Jerarquía en copo de nieve (*Snowflake*): `DimProduct` $\leftarrow$ `DimProductSubcategory` $\leftarrow$ `DimProductCategory`.
  * `DimSalesTerritory` y `DimGeography`: Localización comercial y geográfica.
  * `DimPromotion`: Catálogo de promociones y ofertas por volumen.
  * `DimCurrency`: Monedas de facturación internacional.
* **Dimensiones Específicas por Canal**:
  * **Internet Sales**: `DimCustomer` (Personas naturales B2C) y `DimSalesReason` (Motivos de compra).
  * **Reseller Sales**: `DimReseller` (Tiendas B2B mayoristas) y `DimEmployee` (Fuerza de ventas comercial).
* **Dimensión Degenerada**: `SalesOrderNumber` (Número de pedido almacenado directo en los hechos).

### 2. ¿Cuál es el nivel de granularidad de los datos?
* **Granularidad Atómica**: **Una línea individual facturada dentro de una orden de pedido** (*Sales Order Line Item*).
* **Identificador Clave**: Compuesto degenerado `(SalesOrderNumber, SalesOrderLineNumber)` originado desde `(SalesOrderID, SalesOrderDetailID)` en el sistema OLTP.
* **Discriminante de Canal**: `OnlineOrderFlag = 1` para Internet Sales; `OnlineOrderFlag = 0` para Reseller Sales.

### 3. ¿Cuáles son los indicadores (Medidas) de cada tabla de hechos?
* **Medidas Aditivas (Suman a lo largo de cualquier dimensión)**:
  * `OrderQuantity`: Unidades de producto facturadas.
  * `ExtendedAmount`: Monto bruto ($= \text{OrderQuantity} \times \text{UnitPrice}$).
  * `DiscountAmount`: Descuento total concedido ($= \text{ExtendedAmount} \times \text{DiscountPct}$).
  * `SalesAmount`: Monto neto comercial ($= \text{ExtendedAmount} - \text{DiscountAmount}$).
  * `TotalProductCost`: Costo total ($= \text{OrderQuantity} \times \text{StandardCost}$).
  * `TaxAmt`: Impuesto prorrateado por peso de línea.
  * `Freight`: Flete/transporte prorrateado por peso de línea.
* **Medidas No Aditivas / Semi-Aditivas**:
  * `UnitPrice`: Precio unitario facturado.
  * `ProductStandardCost`: Costo estándar unitario.
  * `UnitPriceDiscountPct`: Porcentaje de descuento aplicado.
* **Indicadores Calculados (BI)**:
  * `GrossMargin`: $\text{SalesAmount} - \text{TotalProductCost}$.
  * `GrossMarginPct`: $(\text{GrossMargin} / \text{SalesAmount}) \times 100\%$.

---

## 📁 Estructura del Repositorio

```text
entrega_etl_adventureworks/
├── config.example.yml          # Plantilla de credenciales y configuración
├── config.yml                  # Configuración activa de conexiones
├── requirements.txt            # Dependencias del proyecto (pandas, sqlalchemy, psycopg2)
├── main.py                     # Script principal de ejecución del pipeline ETL
│
├── etl/                        # Código fuente modular del pipeline
│   ├── __init__.py
│   ├── extract.py              # Extracción desde esquemas Sales, Production, Person
│   ├── transform.py            # Generación de fechas, Surrogate Keys y cálculo de medidas
│   ├── load.py                 # Inserción masiva en PostgreSQL (bulk inserts)
│   └── utils_etl.py            # Manejo de motores de BD y ejecución de DDL
│
├── sql/                        # Scripts SQL DDL
│   └── 01_create_schema.sql    # Creación del modelo dimensional en PostgreSQL
│
├── docs/                       # Documentación técnica completa
│   └── DOCUMENTACION_TECNICA.md# Informe detallado de la entrega
│
└── notebooks/                  # Cuadernos Jupyter para pruebas unitarias
```

---

## 🚀 Instalación y Puesta en Marcha

### 1. Clonar el repositorio y crear entorno virtual
```bash
python -m venv venv

# En Windows PowerShell:
.\venv\Scripts\Activate.ps1

# En Linux/macOS:
source venv/bin/activate

pip install -r requirements.txt
```

### 2. Configurar la conexión a bases de datos
Asegúrate de tener configurado `config.yml` con las credenciales de tu base OLTP y tu base DWH PostgreSQL:
```yaml
OLTP_SOURCE:
  drivername: postgresql+psycopg2
  host: localhost
  port: 5432
  user: postgres
  password: tu_password
  dbname: adventureworks_oltp

DWH_TARGET:
  drivername: postgresql+psycopg2
  host: localhost
  port: 5432
  user: postgres
  password: tu_password
  dbname: adventureworks_dw
```

### 3. Ejecutar el Pipeline ETL
```bash
python main.py
```

---

## 🔗 Cómo vincular este repositorio con GitHub

Para subir este proyecto a un nuevo repositorio en GitHub:

```bash
# 1. Ingresar a la carpeta de la entrega
cd entrega_etl_adventureworks

# 2. Verificar estado de los archivos y git
git status

# 3. Vincular con tu repositorio remoto de GitHub (reemplaza con tu URL)
git remote add origin https://github.com/TU_USUARIO/TU_REPOSITORIO.git

# 4. Cambiar rama a main y subir los cambios
git branch -M main
git push -u origin main
```

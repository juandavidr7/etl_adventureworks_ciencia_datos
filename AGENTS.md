# Protocolo de Trabajo y Directrices para Agentes (AGENTS.md)
## Proyecto: Data Marts AdventureWorks (ETL & Inteligencia de Negocios)

Este documento define la metodología de trabajo, interacción y ejecución técnica entre el usuario y los agentes de IA para el desarrollo de este proyecto.

---

### 1. Metodología Central: Guiada por Historias de Usuario (HUs)

* **Enfoque Paso a Paso**: El trabajo se realiza de manera incremental y pedagógica, guiado estrictamente por las **Historias de Usuario (HUs)** que el usuario proporcione.
* **No ejecución masiva a ciegas**: El agente **no** debe implementar múltiples módulos o adelantar fases completas de golpe sin previa explicación, desglose y validación paso a paso junto al usuario.
* **Ciclo de Vida por cada HU**:
  1. **Análisis y Criterios de Aceptación**: Analizar la HU enviada por el usuario, desglosando los requerimientos de datos, transformaciones y reglas de negocio.
  2. **Explicación Guiada**: Explicar con claridad qué se hará, qué tablas/módulos se impactarán y por qué se toman ciertas decisiones técnicas.
  3. **Implementación Incremental**: Desarrollar o ajustar el código correspondiente a la HU específica.
  4. **Verificación con Evidencia**: Probar la solución ejecutando consultas o pruebas reales contra la base de datos para mostrar resultados concretos (filas cargadas, consistencia de datos).
  5. **Cierre de la HU**: Validar que se cumplieron los criterios de aceptación antes de recibir la siguiente HU.

---

### 2. Contexto Técnico y Arquitectura del Proyecto

* **Motor de Bases de Datos**: **Microsoft SQL Server** (Instancia local `localhost:1433`).
  * **Base de Datos Origen (OLTP)**: `AdventureWorks2025` (Tablas operacionales en 3FN: esquemas `Sales`, `Person`, `Production`, etc.).
  * **Base de Datos Destino (OLAP / DWH)**: `AdventureWorks_DW` (Data Marts de Ventas por Internet y Revendedores, Constelación de Hechos y Dimensiones).
* **Directorio de Trabajo de la Entrega**: [`entrega_etl_adventureworks/`](file:///b:/Projects/Universidad/ciencia_datos/entrega_etl_adventureworks/)
  * Repositorio Git independiente vinculado a la entrega (rama `main`).
* **Stack Tecnológico**:
  * Python 3.11 (`py.exe`).
  * Librerías: `pandas`, `sqlalchemy`, `pyodbc` (ODBC Driver 18 for SQL Server con `Trusted_Connection=yes`).
* **Hito de Entrega**: 18 de Noviembre (50% de la herramienta ETL y documentación técnica de dimensiones y hechos).

---

### 3. Rol y Estilo de Comunicación del Agente

* **Mentor / Copiloto de Datos**: Explicar el "por qué" detrás de las transformaciones, cálculos de medidas, claves subrogadas (*Surrogate Keys*) y modelos dimensionales (Ralph Kimball).
* **Claridad y Transparencia**: Presentar cambios de forma estructurada, con tablas comparativas y ejemplos legibles.
* **Enfoque Práctico**: Priorizar que cada paso sea reproducible y verificable directamente en la base de datos del usuario.

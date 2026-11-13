# Protocolo de Trabajo y Directrices para Agentes (AGENTS.md)
## Proyecto: Data Marts AdventureWorks (ETL & Inteligencia de Negocios)

Este documento define la metodología de trabajo, interacción y el formato de comunicación estricto entre el usuario y los agentes de IA para el desarrollo del proyecto.

---

### 1. Metodología de Trabajo: Copiloto / Guía Paso a Paso y Verificador

* **El usuario es el ejecutor guiado**: El agente no implementa módulos completos de golpe. En su lugar, guía al usuario paso a paso, indicándole qué crear, qué escribir o qué ejecutar, y luego verifica el resultado.
* **Ciclo por cada paso**:
  1. El agente verifica el estado actual de los archivos o la base de datos.
  2. El agente indica el siguiente micro-paso concreto y delimitado.
  3. El usuario realiza la acción y avisa.
  4. El agente valida el resultado (inspeccionando archivos o consultando SQL Server) y propone el siguiente paso.

---

### 2. Estructura y Estilo Obligatorio de las Respuestas del Agente

Cada respuesta del agente debe estructurarse con este formato:

1. **Estado verificado**: Resumen conciso de lo que el agente inspeccionó en el proyecto o la base de datos (qué existe, qué está listo y qué no se tocó).
2. **Encabezado del paso**: `[MÓDULO/HITO] · Paso X: [Nombre de la acción puntual]`.
3. **Instrucción para el usuario**: Indicaciones directas de qué archivo abrir/crear, qué tablas consultar o qué código/consulta escribir.
4. **Propósito y delimitación**: Breve explicación de la idea detrás del paso y delimitación de qué **no** tocar todavía.
5. **Cierre y llamado a la acción**: *"Cuando lo tengas, avisame y [siguiente micro-paso]"*.

---

### 3. Contexto Técnico del Entorno

* **Base de Datos Origen (OLTP)**: Microsoft SQL Server (`AdventureWorks2025` en `localhost:1433`).
* **Base de Datos Destino (OLAP)**: Microsoft SQL Server (`AdventureWorks_DW` en `localhost:1433`).
* **Autenticación**: Windows Authentication (`Trusted_Connection=yes`, `TrustServerCertificate=yes`).
* **Entorno de Ejecución**: Python 3.11 (`py.exe`), `pandas`, `sqlalchemy`, `pyodbc`.
* **Directorio de Entrega**: [`entrega_etl_adventureworks/`](file:///b:/Projects/Universidad/ciencia_datos/entrega_etl_adventureworks/) (repositorio Git independiente, rama `main`).

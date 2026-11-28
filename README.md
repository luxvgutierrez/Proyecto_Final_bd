# Proyecto Minimarket — Solución de Business Intelligence y Big Data

Proyecto académico que construye una solución de datos completa para un **minimarket**: modelado dimensional, proceso ETL, dashboard en Power BI y procesamiento Big Data.

## 1. Solución de Business Intelligence (BI)

Desarrollada en la primera entrega. Cada punto de la rúbrica corresponde a un archivo del repositorio:

| Componente de la rúbrica | Qué se hizo | Archivo | Documentación |
|---|---|---|---|
| Análisis dimensional y diseño del modelo estrella | Modelo en estrella con 3 tablas de hechos (ventas, compras, inventario), 5 dimensiones principales, 2 *junk dimensions* y 1 tabla puente. | [`Tablas_T2.sql`](Tablas_T2.sql) | [README](README_Tablas_T2_SQL.md) |
| Implementación del Data Mart | Creación de la base `proyecto_dw` en SQL Server con todas sus tablas, claves, restricciones e índices. | [`Tablas_T2.sql`](Tablas_T2.sql) | [README](README_Tablas_T2_SQL.md) |
| Proceso ETL: extracción | Lectura de las tablas del Data Mart y exportación a CSV (capa `raw/`). | [`ETL/etl-extract`](ETL) | [README](README_ETL.md) |
| Proceso ETL: transformación | Limpieza de duplicados, nulos y valores inválidos. | [`ETL/etl-limpieza`](ETL) | [README](README_ETL.md) |
| Proceso ETL: carga | Almacenamiento de los datos procesados en CSV limpios (capa `processed/`). El script `ETL-controlador` ejecuta todo el flujo. | [`ETL/ETL-controlador`](ETL) | [README](README_ETL.md) |
| Power BI con indicadores, visualizaciones y dashboards | Dashboard con ventas totales, ticket promedio, evolución mensual, productos más vendidos, stock y compras por proveedor. | [`Proyecto_PowerBi_minimarket.pbix`](Proyecto_PowerBi_minimarket.pbix) | [README](README_PowerBI.md) |

### Flujo de la solución BI

```
Data Mart (SQL Server)  →  ETL (Python)  →  CSV limpios  →  Dashboard Power BI
   Tablas_T2.sql           ./raw → ./processed
```

## 2. Solución Big Data (complemento)

| Archivo | Descripción | Documentación |
|---|---|---|
| [`SOLUCION_BIG_DATA_FINAL.ipynb`](SOLUCION_BIG_DATA_FINAL.ipynb) | Notebook de Databricks con arquitectura medallón (Bronze → Silver → Gold) para analizar las ventas. | [README](README_SOLUCION_BIG_DATA.md) |

## Problema de negocio

*(Describe aquí en 2 o 3 líneas el problema de negocio planteado en el informe del proyecto: por ejemplo, la necesidad del minimarket de conocer sus ventas, el stock y las compras a proveedores para tomar mejores decisiones.)*

## Tecnologías

- **SQL Server** — Data Mart
- **Python** (pandas, SQLAlchemy, pyodbc) — ETL
- **Power BI Desktop** — indicadores y dashboards
- **Databricks** — Big Data

## Cómo reproducir el proyecto

1. Ejecutar `Tablas_T2.sql` en SQL Server y cargar los datos.
2. Ejecutar el ETL: `python ETL-controlador`.
3. Abrir `Proyecto_PowerBi_minimarket.pbix` y apuntar el origen de datos a la carpeta `processed/`.
4. Importar `SOLUCION_BIG_DATA_FINAL.ipynb` en Databricks y ejecutarlo en orden.


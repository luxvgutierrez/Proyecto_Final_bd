# Solución Big Data Final — Arquitectura Medallón en Databricks

Proyecto final de Big Data que implementa un pipeline **Bronze → Silver → Gold** con **PySpark** sobre **Databricks** para analizar las ventas y compras de un negocio minorista (modelo dimensional tipo estrella).

> Notebook: `SOLUCION_BIG_DATA_FINAL_DATABRICKS.ipynb`

## Objetivos

Construir un flujo de datos de extremo a extremo que:

- Ingeste archivos CSV de un modelo dimensional (hechos y dimensiones).
- Valide la calidad de los datos (nulos, duplicados, integridad referencial, valores inválidos).
- Aplique reglas de negocio (descuentos y clasificación de ventas).
- Genere tablas analíticas (capa Gold) listas para consumo en BI.
- Demuestre la escalabilidad de Spark al multiplicar el volumen de datos hasta 5 millones de registros.

## Tecnologías

| Herramienta | Uso |
|---|---|
| Databricks | Plataforma de ejecución y almacenamiento (Unity Catalog / Volumes) |
| Delta Tables | Persistencia de las capas Silver y Gold |
| Python | Lógica de transformación y medición de tiempos |

## Datos de origen

Los CSV se leen desde un Volume de Databricks:

```
/Volumes/workspace/bigdata_final_spaks/final_bigdata/csvv/
```

| Archivo | Tipo | Registros |
|---|---|---:|
| `Fact_Ventas.csv` | Hechos | 5,000 |
| `Fact_Compras.csv` | Hechos | 1,500 |
| `Dim_Cliente.csv` | Dimensión | 300 |
| `Dim_Producto.csv` | Dimensión | 80 |
| `Dim_Tiempo.csv` | Dimensión | 638 |
| `Dim_Trabajador.csv` | Dimensión | 20 |
| `Dim_Proveedor.csv` | Dimensión | — |

**Modelo (estrella):** las tablas de hechos se relacionan con las dimensiones mediante llaves sustitutas (`sk_tiempo`, `sk_cliente`, `sk_producto`, `sk_trabajador`, `sk_proveedor`).

## Arquitectura del pipeline

```
 CSV (Volume)
     │
     ▼
┌──────────┐   ┌──────────────────────────┐   ┌────────────────────────────┐
│  BRONZE  │──▶│          SILVER          │──▶│            GOLD            │
│ Lectura  │   │ Limpieza + reglas de     │   │ Agregaciones y KPIs de     │
│ cruda    │   │ negocio (tablas Delta)   │   │ negocio (tablas Delta)     │
└──────────┘   └──────────────────────────┘   └────────────────────────────┘
```

### Bronze — Ingesta
- Lectura de los CSV con `header=True` e `inferSchema=True`.
- Revisión de esquemas (`printSchema`) y conteo de registros por tabla.

### Silver — Limpieza y transformación
**Validaciones de calidad (EDA):**
- Estadísticos descriptivos de `cantidad`, `precio_unitario`, `importe_total` y `subtotal`.
- Conteo de **valores nulos** por columna en todas las tablas.
- Verificación de que `subtotal = cantidad × precio_unitario` en compras.
- **Integridad referencial** con `left_anti join` (compras vs. productos y tiempo).
- Detección de **duplicados** (`dropDuplicates`) — resultado: 0 en todas las tablas.
- Detección de **valores inválidos** (precios, cantidades e importes negativos) — resultado: ninguno.
- Análisis del periodo de datos (fecha mínima/máxima, distribución por año y día de la semana).

**Reglas de negocio aplicadas a ventas:**

| Columna | Regla |
|---|---|
| `descuento` | 12 % si `cantidad > 3`, de lo contrario 0 % |
| `monto_con_descuento` | `importe_total − (importe_total × descuento)` |
| `clasificacion_venta` | **alta** si importe > 50, **media** si > 20, **baja** en otro caso |

### Gold — Capa analítica
Agregaciones orientadas a preguntas de negocio:

- Resumen general de ventas (promedio, máximo, mínimo, total, cantidad promedio).
- Ventas por año y por mes.
- Ventas mayores al promedio.
- Compras del mes por proveedor y producto (unidades e inversión).
- Variación (inflación) de precios de compra por producto y proveedor.
- Tipo de cliente con más ventas y clientes con mayor monto de compra.
- Trabajador con más ventas.
- Productos más vendidos (por monto y por unidades).
- Distribución de productos por tipo y de clientes por tipo.

## Estructura del notebook

| # | Sección | Descripción |
|---|---|---|
| 1 | Lectura Bronze | Carga de los 7 CSV a DataFrames |
| 2 | Exploración (EDA) | Esquemas, conteos, nulos, duplicados, inválidos, integridad |
| 3 | Capa Silver | Deduplicación, columnas calculadas y persistencia en Delta |
| 4 | Capa Gold | Agregaciones, KPIs y persistencia en Delta |
| 5 | Visualización | `display()` de las tablas Gold para gráficos en Databricks |
| 6 | Escalabilidad | Prueba de rendimiento con 1x, 100x y 1000x el volumen de ventas |

## Tablas generadas

Todas se guardan en el esquema `workspace.bigdata_final_spaks`.

**Silver**

`tb_ventas_silver` · `tb_compras_silver` · `tb_clientes_silver` · `tb_productos_silver` · `tb_tiempo_silver` · `tb_trabajadores_silver` · `tb_proveedores_silver`

**Gold**

| Tabla | Contenido |
|---|---|
| `tb_resumen_ventas_gold` | KPIs generales de ventas |
| `tb_venta_x_anio_gold` | Ventas y monto por año |
| `tb_mes_mayor_venta_gold` | Ranking de meses por monto vendido |
| `tb_compras_mes_gold` | Compras por mes, proveedor y producto |
| `tb_inflacion_producto_gold` | Variación de precios de compra |
| `tb_trabajador_mayor_venta_gold` | Ranking de trabajadores |
| `tb_cliente_mayor_compra_gold` | Ranking de clientes |
| `tb_producto_mas_vendido_gold` | Ranking de productos |
| `tb_ventas_silver_5m` | Tabla de 5 millones de filas para prueba BI |

## Prueba de escalabilidad

Se multiplicó la tabla de ventas con `crossJoin(spark.range(n))` y se midió el tiempo de ejecución de dos agregaciones Gold (por producto y por mes):

| Escenario | Filas | Tiempo |
|---|---:|---:|
| 1x | 5,000 | 1.80 s |
| 100x | 500,000 | 1.81 s |
| 1000x | 5,000,000 | 2.12 s |

**Conclusión:** el tiempo casi no varía aunque el volumen crece 1000 veces, lo que evidencia la capacidad de procesamiento distribuido de Spark. Además se persistió una tabla de 5 millones de registros para probar consultas desde herramientas de BI.

## Cómo ejecutarlo

1. Importa `SOLUCION_BIG_DATA_FINAL_DATABRICKS.ipynb` en tu workspace de Databricks.
2. Sube los CSV a un Volume y ajusta la ruta base si es distinta:
   `/Volumes/workspace/bigdata_final_spaks/final_bigdata/csvv/`
3. Asegúrate de que exista el esquema destino:
   ```sql
   CREATE SCHEMA IF NOT EXISTS workspace.bigdata_final_spaks;
   ```
4. Adjunta el notebook a un cluster o compute serverless.
5. Ejecuta todas las celdas en orden (**Run all**).

## Notas

- Los filtros del análisis de "compra del mes" usan un periodo fijo (marzo 2026); ajusta `mes` y `anio` según tus datos.
- Los gráficos de la sección de visualización solo se muestran dentro de Databricks (`display()`).
- Los tiempos de la prueba de escalabilidad dependen del tamaño y tipo de cómputo utilizado.

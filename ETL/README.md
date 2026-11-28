# Desarrollo del proceso ETL

Proceso ETL de la solución de BI del minimarket, implementado en **Python** (`pandas`, `sqlalchemy`, `pyodbc`). Toma los datos del Data Mart `proyecto_dw` (SQL Server), los limpia y los deja listos para el dashboard de Power BI.

## Archivos

| Archivo | Fase | Función |
|---|---|---|
| `etl-extract` | Extracción | Obtiene las tablas del Data Mart y las guarda en `raw/`. |
| `etl-limpieza` | Transformación y carga | Limpia los datos de `raw/` y guarda el resultado en `processed/`. |
| `ETL-controlador` | Orquestador | Ejecuta las tres fases seguidas, tabla por tabla. |

> Los tres archivos son scripts de Python (`.py`).

## Flujo general

```
Data Mart SQL Server (proyecto_dw)
        │  EXTRACCIÓN
        ▼
  ./raw/<tabla>.csv
        │  TRANSFORMACIÓN
        ▼
  ./processed/<tabla>_Limpio.csv   ← CARGA
        ▼
     Power BI
```

---

## Extracción: identificación y obtención de los datos de origen

**Identificación del origen**

- Sistema: SQL Server, base de datos `proyecto_dw` (Data Mart creado con `Tablas_T2.sql`).
- Conexión: `sqlalchemy` + `pyodbc`, con *ODBC Driver 17 for SQL Server* y autenticación de Windows.

**Tablas identificadas y obtenidas (8)**

| Tipo | Tablas |
|---|---|
| Hechos | `Fact_Ventas`, `Fact_Compras`, `Fact_Inventario_Snapshot` |
| Dimensiones | `Dim_Producto`, `Dim_Cliente`, `Dim_Proveedor`, `Dim_Trabajador`, `Dim_Tiempo` |

**Obtención:** para cada tabla se ejecuta `SELECT * FROM <tabla>` y el resultado se guarda sin modificaciones en `raw/<tabla>.csv` (UTF-8). Si una tabla falla, se muestra el error y el proceso continúa con la siguiente.

---

## Transformación: limpieza, integración y adecuación de los datos

### Limpieza

**Regla general (todas las tablas):** eliminar duplicados exactos.

**Reglas por tabla (requisito RNF03):**

| Tabla | Regla |
|---|---|
| `Fact_Ventas` | `cantidad > 0`, `importe_total >= 0` y sin nulos en `sk_cliente`, `sk_producto`, `sk_tiempo`, `sk_trabajador`. |
| `Fact_Compras` | `cantidad > 0`, `precio_unitario >= 0` y sin nulos en `sk_proveedor`, `sk_producto`, `sk_tiempo`, `sk_trabajador`. |
| `Fact_Inventario_Snapshot` | `stock_cantidad >= 0` y sin nulos en `sk_producto`, `sk_tiempo`. |
| `Dim_Cliente` | Sin nulos en `id_cliente`, `nombres`, `apellidos`. |
| `Dim_Producto` | Sin nulos en `cod_producto`, `descripcion`, `precio_lista`. |
| `Dim_Proveedor` | Sin nulos en `id_provedor`, `nombre_proveedor`. |
| `Dim_Trabajador` | Sin nulos en `id_trabajador`, `nombres`, `apellidos`. |
| `Dim_Tiempo` | Sin nulos en `sk_tiempo`, `fecha`. |

### Integración

Las tablas de los tres procesos de negocio (ventas, compras e inventario) y sus dimensiones se reúnen en una sola capa común, `processed/`, con el mismo formato (CSV UTF-8) y la misma convención de nombres (`<tabla>_Limpio.csv`). Se conservan las claves sustitutas (`sk_...`) de cada tabla, de modo que Power BI pueda relacionar los hechos con sus dimensiones.

### Adecuación

- Exigir claves no nulas en los hechos garantiza que cada registro se pueda asociar a su cliente, producto, trabajador, proveedor y fecha.
- Se descartan cantidades, precios, importes y stocks negativos, que no tienen sentido para los indicadores.
- Los datos quedan en un formato listo para el dashboard, sin que Power BI tenga que corregirlos.

---

## Carga: almacenamiento de los datos procesados

Los datos limpios se almacenan en la carpeta `processed/`, un archivo por tabla:

```
processed/
  Fact_Ventas_Limpio.csv
  Fact_Compras_Limpio.csv
  Fact_Inventario_Snapshot_Limpio.csv
  Dim_Producto_Limpio.csv
  Dim_Cliente_Limpio.csv
  Dim_Proveedor_Limpio.csv
  Dim_Trabajador_Limpio.csv
  Dim_Tiempo_Limpio.csv
```

Estos archivos son la fuente de datos de `Proyecto_PowerBi_minimarket.pbix`. Las carpetas `raw/` y `processed/` se crean automáticamente si no existen.

---

## Requisitos y ejecución

- Python 3.x con `pandas`, `sqlalchemy` y `pyodbc`
- ODBC Driver 17 for SQL Server
- Data Mart creado y con datos cargados

Configurar el servidor al inicio de los scripts:

```python
server   = 'MONITOR'        # cambiar por el nombre de tu servidor
database = 'proyecto_dw'
driver   = 'ODBC Driver 17 for SQL Server'
```

Todo en un paso (recomendado):

```bash
python ETL-controlador
```

O por fases:

```bash
python etl-extract      # extracción  -> ./raw
python etl-limpieza     # transformación y carga -> ./processed
```

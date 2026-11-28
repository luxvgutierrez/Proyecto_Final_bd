# SOLUCION_BIG_DATA_FINAL.ipynb — Solución Big Data con Databricks y Python

Notebook de **Databricks** que procesa los datos de ventas del minimarket con **Python**, siguiendo la **arquitectura medallón** (Bronze → Silver → Gold).

## Arquitectura

```
 BRONZE (datos crudos)        SILVER (datos limpios y enriquecidos)      GOLD (resultados para análisis)
 workspace.bigdata_final  →   workspace.bigdata_final_spaks          →   workspace.bigdata_final_spaks
 tb_*_bronze                  tb_*_silver                                tb_*_gold
```

## Qué hace, paso a paso

### 1. Lectura de la capa Bronze
Carga cinco tablas: ventas, clientes, productos, tiempo y trabajadores (`tb_ventas_bronze`, `tb_cliente_bronze`, `tb_producto_bronze`, `tb_tiempo_bronze`, `tb_trabajador_bronze`).

### 2. Exploración y calidad de datos
- Muestra el esquema de cada tabla y la cantidad de registros.
- Calcula estadísticas descriptivas de `cantidad`, `precio_unitario` e `importe_total`.
- Cuenta **valores nulos** por columna.
- Cuenta **registros duplicados** por tabla.
- Valida que no existan **precios, cantidades ni importes negativos**.

### 3. Capa Silver (limpieza y transformación)
- Elimina duplicados en las cinco tablas.
- Agrega columnas calculadas a las ventas:
  - `descuento`: **12 %** cuando la cantidad es mayor a 3 unidades, 0 en caso contrario.
  - `monto_con_descuento`: importe total menos el descuento.
  - `clasificacion_venta`: **alta** (importe > 50), **media** (importe > 20) o **baja**.
- Guarda las tablas Silver (`tb_ventas_silver`, `tb_clientes_silver`, `tb_productos_silver`, `tb_tiempo_silver`, `tb_trabajadores_silver`).

### 4. Capa Gold (indicadores de negocio)
Se generan y guardan estas tablas:

| Tabla Gold | Contenido |
|---|---|
| `tb_resumen_ventas_gold` | Promedio, venta máxima, venta mínima, total vendido y cantidad promedio. |
| `tb_venta_x_anio_gold` | Cantidad de ventas y total vendido por año. |
| `tb_mes_mayor_venta_gold` | Ventas y total vendido por mes de cada año. |
| `tb_trabajador_mayor_venta_gold` | Ranking de trabajadores por total vendido. |
| `tb_cliente_mayor_compra_gold` | Ranking de clientes por monto de compras. |
| `tb_producto_mas_vendido_gold` | Ranking de productos por monto vendido y unidades. |

El notebook también calcula, para análisis dentro del mismo notebook: ventas por encima del promedio, tipo de cliente con más ventas, producto más vendido por unidades, y cantidad de productos y clientes por tipo.

### 5. Visualización
Usa `display()` para mostrar los resultados principales: ventas por año, ventas por tipo de cliente, ventas por mes, productos más vendidos y resumen general.

## Tecnologías

- Databricks
- Python
- Tablas gestionadas (`saveAsTable`) en el catálogo `workspace`

## Cómo ejecutarlo

1. Importar el notebook en un workspace de Databricks.
2. Contar con las tablas Bronze cargadas en `workspace.bigdata_final` y el esquema `workspace.bigdata_final_spaks` creado.
3. Ejecutar las celdas en orden.

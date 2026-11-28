# Proyecto_PowerBi_minimarket.pbix — Indicadores, visualizaciones y dashboard

Implementación en **Power BI Desktop** de los indicadores y visualizaciones que responden a las necesidades de información del minimarket.

## Fuente de datos

Los CSV limpios que genera el ETL (carpeta `processed/`):

| Tablas de hechos | Tablas de dimensiones |
|---|---|
| `Fact_Ventas_Limpio` | `Dim_Cliente_Limpio` |
| `Fact_Compras_Limpio` | `Dim_Producto_Limpio` |
| `Fact_Inventario_Snapshot_Limpio` | `Dim_Proveedor_Limpio` |
| | `Dim_Tiempo_Limpio` |
| | `Dim_Trabajador_Limpio` |

El modelo sigue la estructura del Data Mart (estrella). Las medidas DAX están agrupadas en una tabla propia llamada `_Medidas_KPI`.

## Indicadores (KPIs)

| Indicador | Qué mide |
|---|---|
| **Ventas Totales** | Monto total vendido. |
| **Ticket Promedio** | Valor promedio por venta. |
| **Cantidad Vendida** | Unidades vendidas. |
| **Stock Actual** | Unidades disponibles por producto. |
| **Monto Compras** | Monto comprado a proveedores. |

## Visualizaciones del dashboard

| Visualización | Indicador | Dimensión de análisis |
|---|---|---|
| Tarjeta | Ventas Totales | — |
| Tarjeta | Ticket Promedio | — |
| Gráfico de líneas | Ventas Totales | Mes |
| Gráfico de barras | Cantidad Vendida | Producto |
| Tabla | Stock Actual | Producto |
| Gráfico de columnas | Monto Compras | Proveedor |
| Imagen | Logo / identidad visual | — |

## Necesidades de información que responde

| Pregunta de negocio | Visualización |
|---|---|
| ¿Cuánto vende el minimarket y cuál es el valor promedio de cada venta? | Tarjetas de Ventas Totales y Ticket Promedio |
| ¿Cómo evolucionan las ventas durante el año? | Gráfico de líneas por mes |
| ¿Qué productos tienen más salida? | Gráfico de barras por producto |
| ¿Cuánto stock hay de cada producto? | Tabla de Stock Actual |
| ¿A qué proveedores se les compra más? | Gráfico de columnas por proveedor |

## Cómo abrirlo

1. Abrir el archivo con Power BI Desktop.
2. Si no encuentra los datos, ejecutar antes el ETL y, en **Transformar datos → Configuración de origen de datos**, apuntar a tu carpeta `processed/`.

## Posición en la solución

```
Data Mart (Tablas_T2.sql) → ETL (Python) → CSV limpios → Power BI
```

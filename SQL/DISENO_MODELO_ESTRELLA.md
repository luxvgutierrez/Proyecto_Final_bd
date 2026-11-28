# Análisis dimensional y diseño del modelo estrella

Proyecto: Data Mart `proyecto_dw` para una cadena de minimarket peruana. Importes en soles (PEN).

## 1. Proceso de negocio y granularidad

| Tabla de hechos | Granularidad declarada | Medidas |
|---|---|---|
| `Fact_Ventas` | Una fila por línea de comprobante de venta | `cantidad`, `importe_total`, `precio_unitario` (calculado) |
| `Fact_Compras` | Una fila por línea de ingreso de mercadería | `cantidad`, `precio_unitario`, `subtotal` (calculado) |
| `Fact_Inventario_Snapshot` | Una fila por producto y día | `stock_cantidad` (medida semi-aditiva) |

La clave sustituta `sk_fact_venta` / `sk_fact_compra` identifica cada línea; `nro_comprobante`, `id_detalle`, `id_ingreso`, `id_detalle_ingreso` y `nro_documento` son dimensiones degeneradas (`Tablas_T2.sql:145`, `Tablas_T2.sql:168`).

## 2. Dimensiones

| Dimensión | Clave | Atributos principales | Tratamiento |
|---|---|---|---|
| `Dim_Tiempo` | `sk_tiempo` (AAAAMMDD) | fecha, anio, trimestre, mes, nombre_mes, dia, nombre_dia, es_fin_semana | Dimensión conforme; fecha única |
| `Dim_Cliente` | `sk_cliente` | id_cliente, dni, nombres, apellidos, tipo_cliente, dirección | SCD tipo 2 (`fecha_inicio`, `fecha_fin`, `es_vigente`) |
| `Dim_Producto` | `sk_producto` | cod_producto, descripción, tipo_producto, estado, precio_lista | SCD tipo 2; tipo desnormalizado dentro de la dimensión |
| `Dim_Proveedor` | `sk_proveedor` | id_provedor, nombre, tipo_proveedor, límite de crédito, plazo de pago | SCD tipo 2; tipo desnormalizado |
| `Dim_Trabajador` | `sk_trabajador` | id_trabajador, nombres, apellidos, tipo_trabajador, cat_laboral | SCD tipo 2 |
| `Dim_Condicion_Venta` | `sk_condicion_venta` | tipo_comprobante, tipo_venta, metodo_pago, estado_pago | Junk dimension (13 combinaciones) |
| `Dim_Documento_Ingreso` | `sk_documento_ingreso` | tipo_documento, tipo_pago | Junk dimension (5 combinaciones) |

`Bridge_Abastecimiento` resuelve la relación N:M entre producto y proveedor, con `precio_abastecimiento` como atributo de la relación. Es la única tabla puente; el resto del modelo mantiene forma de estrella.

## 3. Modelo estrella

```mermaid
erDiagram
    Dim_Tiempo ||--o{ Fact_Ventas : sk_tiempo
    Dim_Cliente ||--o{ Fact_Ventas : sk_cliente
    Dim_Trabajador ||--o{ Fact_Ventas : sk_trabajador
    Dim_Producto ||--o{ Fact_Ventas : sk_producto
    Dim_Condicion_Venta ||--o{ Fact_Ventas : sk_condicion_venta

    Dim_Tiempo ||--o{ Fact_Compras : sk_tiempo
    Dim_Proveedor ||--o{ Fact_Compras : sk_proveedor
    Dim_Trabajador ||--o{ Fact_Compras : sk_trabajador
    Dim_Producto ||--o{ Fact_Compras : sk_producto
    Dim_Documento_Ingreso ||--o{ Fact_Compras : sk_documento_ingreso

    Dim_Tiempo ||--o{ Fact_Inventario_Snapshot : sk_tiempo
    Dim_Producto ||--o{ Fact_Inventario_Snapshot : sk_producto

    Dim_Producto ||--o{ Bridge_Abastecimiento : sk_producto
    Dim_Proveedor ||--o{ Bridge_Abastecimiento : sk_proveedor
```

Decisión de diseño: los tipos de producto y proveedor se guardan desnormalizados en su dimensión para evitar copos de nieve y simplificar los modelos de Power BI. Las dimensiones con SCD tipo 2 permiten conservar el histórico sin alterar las claves referenciadas por los hechos.

## 4. Reglas de calidad (RNF03)

- Eliminar duplicados exactos en todas las tablas.
- `Fact_Ventas`: `cantidad > 0`, `importe_total >= 0`, claves foráneas no nulas.
- `Fact_Compras`: `cantidad > 0`, `precio_unitario >= 0`, claves foráneas no nulas.
- `Fact_Inventario_Snapshot`: `stock_cantidad >= 0`, claves `sk_producto` y `sk_tiempo` no nulas.
- Dimensiones: no nulos en clave de negocio y atributos obligatorios.
- Integridad referencial verificada: 0 claves huérfanas en los CSV procesados.

## 5. Trazabilidad de indicadores

Los indicadores del notebook (`SOLUCION_BIG_DATA_FINAL.ipynb`) se derivan de este modelo:

| Indicador | Origen | Capa gold |
|---|---|---|
| Resumen de ventas (promedio, máxima, mínima, total, cantidad promedio) | `Fact_Ventas` | `tb_resumen_ventas_gold` |
| Ventas por año y por mes | `Fact_Ventas` + `Dim_Tiempo` | `tb_venta_x_anio_gold`, `tb_mes_mayor_venta_gold` |
| Ventas mayores al promedio | `Fact_Ventas` | `tb_venta_mayor_promedio_gold` |
| Ventas por tipo de cliente y cliente con mayor pago | `Fact_Ventas` + `Dim_Cliente` | `tb_cliente_mayor_compra_gold` |
| Trabajador con mayor venta | `Fact_Ventas` + `Dim_Trabajador` | `tb_trabajador_mayor_venta_gold` |
| Producto más vendido (unidades e importe) | `Fact_Ventas` + `Dim_Producto` | `tb_producto_mas_vendido_gold` |

En Power BI las medidas base del reporte son `Ventas Totales`, `Ticket Promedio`, `Cantidad Vendida`, `Stock Actual` y `Monto Compras` (`_Medidas_KPI`). Las medidas complementarias están en `PowerBI/Medidas_DAX.dax`.

## 6. Orden de despliegue

1. `Tablas_T2.sql`: crea la base y el esquema (11 tablas, llaves foráneas e índices).
2. `datos_prueba_proyecto_dw_minimarket.sql`: puebla el Data Mart con datos sintéticos.
3. `ETL/etl-extract`, `ETL/etl-limpieza`, `ETL/etl-load` o `ETL/ETL-controlador`: extraen a `raw/`, limpian a `processed/` y cargan de vuelta al Data Mart.
4. `Proyecto_PowerBi_minimarket.pbix`: consume los CSV de `processed/` y las medidas DAX.

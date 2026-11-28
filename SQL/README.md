# Tablas_T2.sql — Modelo estrella e implementación del Data Mart

Script de SQL Server que cubre dos puntos de la solución de BI:

1. **Análisis dimensional y diseño del modelo estrella**
2. **Implementación del Data Mart** (base de datos `proyecto_dw`)

---

## 1. Análisis dimensional y diseño del modelo estrella

El análisis siguió los cuatro pasos del diseño dimensional: elegir el proceso de negocio, declarar la granularidad, identificar las dimensiones y definir las medidas.

### Paso 1. Procesos de negocio

| Proceso | Tabla de hechos | Qué registra |
|---|---|---|
| Ventas | `Fact_Ventas` | Cada línea vendida en un comprobante. |
| Compras | `Fact_Compras` | Cada línea de mercadería que ingresa al minimarket. |
| Inventario | `Fact_Inventario_Snapshot` | El stock de cada producto al final de cada día. |

### Paso 2. Granularidad

| Tabla de hechos | Una fila representa... |
|---|---|
| `Fact_Ventas` | una línea de comprobante de venta |
| `Fact_Compras` | una línea de ingreso de mercadería |
| `Fact_Inventario_Snapshot` | un producto en un día (snapshot periódico) |

### Paso 3. Dimensiones y matriz del bus

Las dimensiones compartidas (tiempo, producto, trabajador) permiten analizar los procesos de forma conjunta.

| Dimensión | Ventas | Compras | Inventario |
|---|:---:|:---:|:---:|
| `Dim_Tiempo` | X | X | X |
| `Dim_Producto` | X | X | X |
| `Dim_Trabajador` | X | X | |
| `Dim_Cliente` | X | | |
| `Dim_Proveedor` | | X | |
| `Dim_Condicion_Venta` | X | | |
| `Dim_Documento_Ingreso` | | X | |

| Dimensión | Atributos principales |
|---|---|
| `Dim_Tiempo` | Fecha, año, trimestre, mes, nombre del mes, día, día de la semana, fin de semana. La clave `sk_tiempo` tiene formato `AAAAMMDD`. |
| `Dim_Cliente` | DNI, nombres, apellidos, fecha de nacimiento, correo, teléfono, tipo de cliente, dirección. |
| `Dim_Trabajador` | DNI, nombres, apellidos, fecha de nacimiento, tipo de trabajador, categoría laboral. |
| `Dim_Producto` | Descripción, tipo de producto, estado, precio de lista. |
| `Dim_Proveedor` | Nombre, tipo de proveedor, límite de crédito, plazo de pago, tipo de pago, estado de crédito, delivery, teléfono. |
| `Dim_Condicion_Venta` | Tipo de comprobante (factura o boleta), tipo de venta (online o presencial), método de pago, estado de pago. |
| `Dim_Documento_Ingreso` | Tipo de documento y tipo de pago del ingreso. |

### Paso 4. Medidas

| Tabla de hechos | Medidas | Tipo |
|---|---|---|
| `Fact_Ventas` | `cantidad`, `importe_total` | Aditivas |
| | `precio_unitario` (importe ÷ cantidad) | Calculada |
| `Fact_Compras` | `cantidad`, `precio_unitario` | Aditiva / no aditiva |
| | `subtotal` (cantidad × precio) | Calculada |
| `Fact_Inventario_Snapshot` | `stock_cantidad` | Semi-aditiva (se suma entre productos, no entre fechas) |

### Diagrama del modelo estrella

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

    Dim_Proveedor ||--o{ Bridge_Abastecimiento : sk_proveedor
    Dim_Producto ||--o{ Bridge_Abastecimiento : sk_producto
```

### Decisiones de diseño

| Decisión | Dónde se aplica | Por qué |
|---|---|---|
| Claves sustitutas (`sk_...`) | Todas las dimensiones | Independizan el Data Mart de las claves del sistema origen. Se conserva la clave de negocio (`id_cliente`, `cod_producto`, etc.). |
| Historial de cambios (SCD tipo 2) | Cliente, trabajador, producto, proveedor | Las columnas `fecha_inicio`, `fecha_fin` y `es_vigente` conservan versiones anteriores de un registro. |
| Desnormalización | Tipo de producto en `Dim_Producto`, tipo de proveedor en `Dim_Proveedor` | Esquema estrella puro: menos uniones y consultas más simples. |
| Junk dimensions | `Dim_Condicion_Venta`, `Dim_Documento_Ingreso` | Agrupan atributos de baja cardinalidad en una sola dimensión. |
| Dimensiones degeneradas | `nro_comprobante`, `id_detalle`, `id_ingreso`, `id_detalle_ingreso`, `nro_documento` | Son identificadores del documento que no tienen atributos propios, por lo que viven en el hecho. |
| Tabla puente | `Bridge_Abastecimiento` | Resuelve la relación muchos a muchos entre proveedor y producto, y guarda el `precio_abastecimiento`. |
| Snapshot periódico | `Fact_Inventario_Snapshot` | El stock es un estado, no un evento, por lo que se registra producto por día. |

---

## 2. Implementación del Data Mart

El script crea físicamente el Data Mart en SQL Server.

### Objetos creados

| Objeto | Cantidad | Detalle |
|---|:---:|---|
| Base de datos | 1 | `proyecto_dw`, se crea solo si no existe. |
| Tablas | 11 | 7 dimensiones, 1 tabla puente y 3 tablas de hechos. |
| Claves primarias | 11 | Una por tabla (las del puente y del snapshot son compuestas). |
| Claves foráneas | 14 | Garantizan que cada hecho apunte a una dimensión existente. |
| Restricciones `UNIQUE` | 9 | Sobre la clave de negocio, para no cargar dos veces el mismo registro. |
| Valores por defecto | 8 | Fecha de inicio y vigencia de las dimensiones con historial. |
| Columnas calculadas persistidas | 2 | `precio_unitario` en ventas y `subtotal` en compras. |
| Índices | 6 | Sobre `sk_tiempo`, `sk_cliente`, `sk_producto` y `sk_proveedor` de los hechos. |

### Orden de creación

1. Dimensiones, porque los hechos dependen de ellas.
2. Tabla puente.
3. Tablas de hechos.
4. Índices sobre las claves foráneas de los hechos.

### Cómo ejecutarlo

1. Abrir `Tablas_T2.sql` en SQL Server Management Studio.
2. Ejecutarlo completo sobre tu instancia, una sola vez: si las tablas ya existen, fallará al intentar recrearlas.
3. Cargar los datos en las tablas.

### Siguiente paso

Los datos de este Data Mart son la fuente del proceso ETL (carpeta `ETL/`).

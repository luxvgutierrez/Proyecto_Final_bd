import os
import time
from datetime import datetime

import pyodbc

BASE = r'C:\Users\admin\Desktop\Proyecto_Final_bd'
DATOS = os.path.join(BASE, 'nuevos datos')
PROCESSED = os.path.join(BASE, 'ETL', 'processed')
LOG = os.path.join(BASE, 'Registro_Experimentacion.txt')
CADENA = r'DRIVER={ODBC Driver 17 for SQL Server};SERVER=(localdb)\MSSQLLocalDB;Trusted_Connection=yes;'

ARCHIVOS = {
    'Ventas_Prueba_A': (
        os.path.join(DATOS, 'Ventas_Prueba_A.csv'),
        ['sk_fact_venta', 'sk_tiempo', 'sk_cliente', 'sk_trabajador', 'sk_producto', 'sk_condicion_venta', 'nro_comprobante', 'id_detalle', 'cantidad', 'importe_total', 'precio_unitario'],
    ),
    'Ventas_Prueba_B': (
        os.path.join(DATOS, 'Ventas_Prueba_B.csv'),
        ['sk_fact_venta', 'sk_tiempo', 'sk_cliente', 'sk_trabajador', 'sk_producto', 'sk_condicion_venta', 'nro_comprobante', 'id_detalle', 'cantidad', 'importe_total', 'precio_unitario'],
    ),
    'Compras_Prueba_C': (
        os.path.join(DATOS, 'Compras_Prueba_C.csv'),
        ['sk_fact_compra', 'sk_tiempo', 'sk_proveedor', 'sk_trabajador', 'sk_producto', 'sk_documento_ingreso', 'id_ingreso', 'id_detalle_ingreso', 'nro_documento', 'cantidad', 'precio_unitario', 'subtotal'],
    ),
    'Dim_Tiempo': (
        os.path.join(PROCESSED, 'Dim_Tiempo_Limpio.csv'),
        ['sk_tiempo', 'fecha', 'anio', 'trimestre', 'mes', 'nombre_mes', 'dia', 'dia_semana', 'nombre_dia', 'es_fin_semana'],
    ),
    'Dim_Producto': (
        os.path.join(PROCESSED, 'Dim_Producto_Limpio.csv'),
        ['sk_producto', 'cod_producto', 'descripcion', 'cod_tipo_producto', 'tipo_producto', 'estado_producto', 'precio_lista', 'fecha_inicio', 'fecha_fin', 'es_vigente'],
    ),
}

FINALES = {
    'Ventas_Prueba_A': """CREATE TABLE dbo.Ventas_Prueba_A (sk_fact_venta BIGINT PRIMARY KEY, sk_tiempo INT, sk_producto INT, sk_condicion_venta INT, cantidad INT, importe_total DECIMAL(12,2), precio_unitario DECIMAL(10,2))""",
    'Ventas_Prueba_B': """CREATE TABLE dbo.Ventas_Prueba_B (sk_fact_venta BIGINT PRIMARY KEY, sk_tiempo INT, sk_producto INT, sk_condicion_venta INT, cantidad INT, importe_total DECIMAL(12,2), precio_unitario DECIMAL(10,2))""",
    'Compras_Prueba_C': """CREATE TABLE dbo.Compras_Prueba_C (sk_fact_compra BIGINT PRIMARY KEY, sk_tiempo INT, sk_proveedor INT, sk_producto INT, cantidad INT, precio_unitario DECIMAL(10,2), subtotal DECIMAL(12,2))""",
    'Dim_Tiempo': """CREATE TABLE dbo.Dim_Tiempo (sk_tiempo INT PRIMARY KEY, anio INT, nombre_mes VARCHAR(20))""",
    'Dim_Producto': """CREATE TABLE dbo.Dim_Producto (sk_producto INT PRIMARY KEY, descripcion VARCHAR(255))""",
}

INSERT_FINALES = {
    'Ventas_Prueba_A': """INSERT INTO dbo.Ventas_Prueba_A SELECT CAST(sk_fact_venta AS BIGINT), CAST(sk_tiempo AS INT), CAST(sk_producto AS INT), CAST(sk_condicion_venta AS INT), CAST(cantidad AS INT), CAST(importe_total AS DECIMAL(12,2)), CAST(precio_unitario AS DECIMAL(10,2)) FROM dbo.stg_Ventas_Prueba_A""",
    'Ventas_Prueba_B': """INSERT INTO dbo.Ventas_Prueba_B SELECT CAST(sk_fact_venta AS BIGINT), CAST(sk_tiempo AS INT), CAST(sk_producto AS INT), CAST(sk_condicion_venta AS INT), CAST(cantidad AS INT), CAST(importe_total AS DECIMAL(12,2)), CAST(precio_unitario AS DECIMAL(10,2)) FROM dbo.stg_Ventas_Prueba_B""",
    'Compras_Prueba_C': """INSERT INTO dbo.Compras_Prueba_C SELECT CAST(sk_fact_compra AS BIGINT), CAST(sk_tiempo AS INT), CAST(sk_proveedor AS INT), CAST(sk_producto AS INT), CAST(cantidad AS INT), CAST(precio_unitario AS DECIMAL(10,2)), CAST(subtotal AS DECIMAL(12,2)) FROM dbo.stg_Compras_Prueba_C""",
    'Dim_Tiempo': """INSERT INTO dbo.Dim_Tiempo SELECT CAST(sk_tiempo AS INT), CAST(anio AS INT), nombre_mes FROM dbo.stg_Dim_Tiempo""",
    'Dim_Producto': """INSERT INTO dbo.Dim_Producto SELECT CAST(sk_producto AS INT), descripcion FROM dbo.stg_Dim_Producto""",
}

CONSULTAS = [
    ('Q1_Agregacion_Ventas_A', """SELECT sk_producto, SUM(cantidad) AS unidades, SUM(importe_total) AS total FROM dbo.Ventas_Prueba_A GROUP BY sk_producto ORDER BY total DESC"""),
    ('Q2_Ventas_B_por_Mes', """SELECT t.anio, t.nombre_mes, COUNT(*) AS registros, SUM(v.importe_total) AS total FROM dbo.Ventas_Prueba_B v JOIN dbo.Dim_Tiempo t ON v.sk_tiempo = t.sk_tiempo GROUP BY t.anio, t.nombre_mes ORDER BY t.anio, t.nombre_mes"""),
    ('Q3_Compras_por_Proveedor', """SELECT sk_proveedor, SUM(cantidad) AS unidades, SUM(subtotal) AS total FROM dbo.Compras_Prueba_C GROUP BY sk_proveedor ORDER BY total DESC"""),
    ('Q4_Join_Tres_Fuentes', """SELECT p.descripcion, SUM(a.cantidad) AS uds_2025, SUM(b.cantidad) AS uds_2026, SUM(c.cantidad) AS uds_compras FROM dbo.Dim_Producto p LEFT JOIN dbo.Ventas_Prueba_A a ON p.sk_producto = a.sk_producto LEFT JOIN dbo.Ventas_Prueba_B b ON p.sk_producto = b.sk_producto LEFT JOIN dbo.Compras_Prueba_C c ON p.sk_producto = c.sk_producto GROUP BY p.descripcion ORDER BY uds_2025 DESC"""),
]


def ejecutar(con, sql):
    cur = con.cursor()
    cur.execute(sql)
    cur.close()


def medir(con, sql, repeticiones=3):
    tiempos = []
    filas = 0
    for _ in range(repeticiones):
        inicio = time.perf_counter()
        cur = con.cursor()
        cur.execute(sql)
        filas = len(cur.fetchall())
        cur.close()
        tiempos.append((time.perf_counter() - inicio) * 1000)
    return min(tiempos), sum(tiempos) / len(tiempos), max(tiempos), filas


con = pyodbc.connect(CADENA, autocommit=True)
ejecutar(con, "IF DB_ID('ExperimentoMinimarket') IS NULL CREATE DATABASE ExperimentoMinimarket")
ejecutar(con, 'USE ExperimentoMinimarket')

lineas = []
lineas.append('=' * 78)
lineas.append(f'REGISTRO DE EXPERIMENTACION - {datetime.now():%Y-%m-%d %H:%M:%S}')
lineas.append('Motor: SQL Server 2025 Express LocalDB (instancia (localdb)\\MSSQLLocalDB)')
lineas.append('Base de trabajo: ExperimentoMinimarket (creada para la prueba, sin tocar proyecto_dw)')
lineas.append('Fuentes: nuevos datos/Ventas_Prueba_A.csv, Ventas_Prueba_B.csv, Compras_Prueba_C.csv')
lineas.append('Metodo: BULK INSERT a tablas stage VARCHAR y conversion a tablas tipadas; 3 repeticiones por consulta')
lineas.append('')

for nombre, ddl in FINALES.items():
    ejecutar(con, f'DROP TABLE IF EXISTS dbo.{nombre}')
    ejecutar(con, ddl)

cargas = {}
for nombre, (ruta, columnas) in ARCHIVOS.items():
    columnas_sql = ', '.join(f'[{c}] VARCHAR(255)' for c in columnas)
    ejecutar(con, f'DROP TABLE IF EXISTS dbo.stg_{nombre}')
    ejecutar(con, f'CREATE TABLE dbo.stg_{nombre} ({columnas_sql})')
    ruta_sql = ruta.replace('\\', '\\\\')
    sql_carga = f"BULK INSERT dbo.stg_{nombre} FROM '{ruta_sql}' WITH (FORMAT='CSV', FIRSTROW=2, CODEPAGE='65001', FIELDQUOTE='\"')"
    inicio = time.perf_counter()
    ejecutar(con, sql_carga)
    ejecutar(con, INSERT_FINALES[nombre])
    cargas[nombre] = (time.perf_counter() - inicio) * 1000
    filas = con.cursor().execute(f'SELECT COUNT(*) FROM dbo.{nombre}').fetchone()[0]
    lineas.append(f'CARGA {nombre}: {cargas[nombre]:.1f} ms | {filas} filas')

lineas.append('')
lineas.append('CONSULTAS (tiempo de respuesta en milisegundos)')
for etiqueta, sql in CONSULTAS:
    minimo, promedio, maximo, filas = medir(con, sql)
    lineas.append(f'{etiqueta}: min {minimo:.1f} ms | prom {promedio:.1f} ms | max {maximo:.1f} ms | {filas} filas devueltas')
    print(f'{etiqueta}: {promedio:.1f} ms')

lineas.append('')
lineas.append('DATABRICKS: pendiente de ejecucion. Notebook: Experimentos/experimento_databricks.ipynb')
lineas.append('Para registrar los tiempos de Databricks, ejecuta el notebook y copia su salida a este archivo.')
lineas.append('=' * 78)

with open(LOG, 'a', encoding='utf-8') as archivo:
    archivo.write('\n'.join(lineas) + '\n')

print('Log guardado en:', LOG)
con.close()

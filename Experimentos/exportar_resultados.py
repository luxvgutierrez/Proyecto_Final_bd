import csv
import os

import pyodbc

BASE = r'C:\Users\admin\Desktop\Proyecto_Final_bd'
SALIDA = os.path.join(BASE, 'Experimentos', 'Resultados')
CADENA = r'DRIVER={ODBC Driver 17 for SQL Server};SERVER=(localdb)\MSSQLLocalDB;DATABASE=ExperimentoMinimarket;Trusted_Connection=yes;'

CONSULTAS = [
    ('Q1_Agregacion_Ventas_A', """SELECT sk_producto, SUM(cantidad) AS unidades, SUM(importe_total) AS total FROM dbo.Ventas_Prueba_A GROUP BY sk_producto ORDER BY total DESC"""),
    ('Q2_Ventas_B_por_Mes', """SELECT t.anio, t.nombre_mes, COUNT(*) AS registros, SUM(v.importe_total) AS total FROM dbo.Ventas_Prueba_B v JOIN dbo.Dim_Tiempo t ON v.sk_tiempo = t.sk_tiempo GROUP BY t.anio, t.nombre_mes ORDER BY t.anio, t.nombre_mes"""),
    ('Q3_Compras_por_Proveedor', """SELECT sk_proveedor, SUM(cantidad) AS unidades, SUM(subtotal) AS total FROM dbo.Compras_Prueba_C GROUP BY sk_proveedor ORDER BY total DESC"""),
    ('Q4_Join_Tres_Fuentes', """SELECT p.descripcion, SUM(a.cantidad) AS uds_2025, SUM(b.cantidad) AS uds_2026, SUM(c.cantidad) AS uds_compras FROM dbo.Dim_Producto p LEFT JOIN dbo.Ventas_Prueba_A a ON p.sk_producto = a.sk_producto LEFT JOIN dbo.Ventas_Prueba_B b ON p.sk_producto = b.sk_producto LEFT JOIN dbo.Compras_Prueba_C c ON p.sk_producto = c.sk_producto GROUP BY p.descripcion ORDER BY uds_2025 DESC"""),
]

con = pyodbc.connect(CADENA)
for nombre, sql in CONSULTAS:
    cur = con.execute(sql)
    encabezados = [columna[0] for columna in cur.description]
    filas = cur.fetchall()
    ruta = os.path.join(SALIDA, nombre + '.csv')
    with open(ruta, 'w', encoding='utf-8-sig', newline='') as archivo:
        escritor = csv.writer(archivo)
        escritor.writerow(encabezados)
        escritor.writerows(filas)
    print(nombre, len(filas), 'filas ->', ruta)
    cur.close()
con.close()

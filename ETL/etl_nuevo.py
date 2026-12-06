#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ETL interactivo.

Al levantarlo primero pregunta QUE archivos quieres procesar (nombre o ruta).
Recien cuando indicas uno o mas archivos, comienza el proceso de ETL:
    lectura -> capa raw -> limpieza (RNF03) -> capa processed.
Al final guarda el tiempo de respuesta en
    Experimentos/Resultados/reporte_etl_<fecha>.txt
    Experimentos/Resultados/rendimiento_etl_<fecha>.csv

Uso:
    python etl_nuevo.py
"""

from __future__ import annotations

import csv
import platform
import socket
import sys
import time
from datetime import datetime
from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
PROYECTO_DIR = BASE_DIR.parent
RAW_DIR = BASE_DIR / "raw"
PROCESSED_DIR = BASE_DIR / "processed"
LOG_DIR = PROYECTO_DIR / "Experimentos" / "Resultados"

CARPETAS_BUSQUEDA = [
    PROYECTO_DIR,
    PROYECTO_DIR / "datos_expe",
    PROYECTO_DIR / "nuevos datos",
    BASE_DIR,
    BASE_DIR / "raw",
]


def listar_disponibles() -> list[Path]:
    vistas: dict[str, Path] = {}
    for carpeta in CARPETAS_BUSQUEDA:
        if carpeta.is_dir():
            for ruta in sorted(carpeta.glob("*.csv")):
                vistas.setdefault(str(ruta.resolve()), ruta)
    return list(vistas.values())


def resolver_archivo(entrada: str) -> Path | None:
    """Acepta nombre (Ventas_10000), nombre con .csv, ruta relativa o absoluta."""
    entrada = entrada.strip().strip('"').strip("'")
    if not entrada:
        return None
    if not entrada.lower().endswith(".csv"):
        entrada += ".csv"
    candidatos = [Path(entrada)]
    candidatos += [base / entrada for base in CARPETAS_BUSQUEDA]
    for ruta in candidatos:
        try:
            if ruta.exists() and ruta.is_file():
                return ruta.resolve()
        except OSError:
            continue
    return None


def detectar_tabla(df: pd.DataFrame, stem: str) -> str:
    cols = set(df.columns)
    if {"nro_comprobante", "importe_total"} <= cols:
        return "Fact_Ventas"
    if {"subtotal", "sk_proveedor"} <= cols:
        return "Fact_Compras"
    if "stock_cantidad" in cols:
        return "Fact_Inventario_Snapshot"
    if {"cod_producto", "descripcion"} <= cols:
        return "Dim_Producto"
    if {"id_cliente", "nombres", "apellidos"} <= cols:
        return "Dim_Cliente"
    if {"id_trabajador", "nombres", "apellidos"} <= cols:
        return "Dim_Trabajador"
    if {"id_provedor", "nombre_proveedor"} <= cols:
        return "Dim_Proveedor"
    if {"fecha", "anio"} <= cols:
        return "Dim_Tiempo"
    return stem


def base_salida(tabla: str, stem: str) -> str:
    """Nombre de salida unico por archivo de entrada (no se pisan entre si).

    Ventas_1500 + Fact_Ventas  -> Fact_Ventas_1500
    Ventas_10000 + Fact_Ventas -> Fact_Ventas_10000
    Dim_Tiempo + Dim_Tiempo    -> Dim_Tiempo
    """
    if stem == tabla:
        return tabla
    partes = stem.split("_", 1)
    if partes[0] and partes[0].lower() in tabla.lower():
        sufijo = partes[1] if len(partes) == 2 else ""
        return f"{tabla}_{sufijo}" if sufijo else tabla
    return f"{tabla}_{stem}"


def _nulos(df: pd.DataFrame, columnas: list[str]) -> pd.DataFrame:
    existentes = [c for c in columnas if c in df.columns]
    return df.dropna(subset=existentes) if existentes else df


def _num(df: pd.DataFrame, col: str) -> pd.Series:
    """Convierte una columna a numerico solo para validar (NaN si no es valido)."""
    return pd.to_numeric(df[col], errors="coerce")


def limpiar(df: pd.DataFrame, tabla: str) -> pd.DataFrame:
    df = df.drop_duplicates()
    if tabla == "Fact_Ventas" and {"cantidad", "importe_total"} <= set(df.columns):
        df = df[(_num(df, "cantidad") > 0) & (_num(df, "importe_total") >= 0)]
        df = _nulos(df, ["sk_cliente", "sk_producto", "sk_tiempo", "sk_trabajador"])
    elif tabla == "Fact_Compras" and {"cantidad", "precio_unitario"} <= set(df.columns):
        df = df[(_num(df, "cantidad") > 0) & (_num(df, "precio_unitario") >= 0)]
        df = _nulos(df, ["sk_proveedor", "sk_producto", "sk_tiempo", "sk_trabajador"])
    elif tabla == "Fact_Inventario_Snapshot" and "stock_cantidad" in df.columns:
        df = df[_num(df, "stock_cantidad") >= 0]
        df = _nulos(df, ["sk_producto", "sk_tiempo"])
    elif tabla == "Dim_Cliente":
        df = _nulos(df, ["id_cliente", "nombres", "apellidos"])
    elif tabla == "Dim_Producto":
        df = _nulos(df, ["cod_producto", "descripcion", "precio_lista"])
    elif tabla == "Dim_Proveedor":
        df = _nulos(df, ["id_provedor", "nombre_proveedor"])
    elif tabla == "Dim_Trabajador":
        df = _nulos(df, ["id_trabajador", "nombres", "apellidos"])
    elif tabla == "Dim_Tiempo":
        df = _nulos(df, ["sk_tiempo", "fecha"])
    return df


def procesar(ruta: Path) -> dict:
    print(f"\n--- Procesando: {ruta.name} ---")

    t0 = time.perf_counter()
    print("1. Leyendo archivo...")
    df = pd.read_csv(ruta, dtype=str)
    if "id_detalle" in df.columns:
        s = df["id_detalle"].astype("string")
        df["id_detalle"] = s.str.replace(r"\.0$", "", regex=True).str.zfill(6)
    t_leer = (time.perf_counter() - t0) * 1000
    print(f"   -> {len(df)} filas leidas en {t_leer:.1f} ms")

    tabla = detectar_tabla(df, ruta.stem)
    base = base_salida(tabla, ruta.stem)
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    ruta_raw = RAW_DIR / f"{base}.csv"
    ruta_proc = PROCESSED_DIR / f"{base}_Limpio.csv"

    t0 = time.perf_counter()
    print("2. Guardando capa raw...")
    if ruta_raw.resolve() == ruta.resolve():
        print(f"   -> {ruta_raw.name} ya es la capa raw; no se sobrescribe")
        t_raw = 0.0
    else:
        df.to_csv(ruta_raw, index=False, encoding="utf-8")
        t_raw = (time.perf_counter() - t0) * 1000
        print(f"   -> {ruta_raw.name} ({ruta_raw.stat().st_size} bytes) en {t_raw:.1f} ms")

    t0 = time.perf_counter()
    print("3. Aplicando reglas de calidad (RNF03: duplicados y nulos)...")
    df_limpio = limpiar(df, tabla)
    t_limp = (time.perf_counter() - t0) * 1000
    descartadas = len(df) - len(df_limpio)
    print(f"   -> {len(df_limpio)} filas limpias ({descartadas} descartadas) en {t_limp:.1f} ms")

    t0 = time.perf_counter()
    print("4. Guardando capa processed...")
    df_limpio.to_csv(ruta_proc, index=False, encoding="utf-8")
    t_proc = (time.perf_counter() - t0) * 1000
    print(f"   -> {ruta_proc.name} ({ruta_proc.stat().st_size} bytes) en {t_proc:.1f} ms")

    total = t_leer + t_raw + t_limp + t_proc
    print(f"   == {base}: TOTAL {total:.1f} ms")

    return {
        "archivo": ruta.name,
        "tabla": tabla,
        "leidas": len(df),
        "limpias": len(df_limpio),
        "quitadas": descartadas,
        "t_leer_ms": t_leer,
        "t_raw_ms": t_raw,
        "t_limpieza_ms": t_limp,
        "t_proc_ms": t_proc,
        "total_ms": total,
        "tamano_raw": ruta_raw.stat().st_size,
        "tamano_proc": ruta_proc.stat().st_size,
        "salida_raw": str(ruta_raw),
        "salida": str(ruta_proc),
    }


def info_entorno() -> dict:
    return {
        "fecha": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "host": socket.gethostname(),
        "sistema": platform.platform(),
        "procesador": platform.processor() or platform.machine(),
        "python": sys.version.split()[0],
        "pandas": pd.__version__,
    }


def escribir_reporte(resultados: list[dict], entorno: dict, ruta_txt: Path,
                     ruta_csv: Path) -> str:
    """Graba el tiempo de respuesta en TXT y las metricas en CSV."""
    ruta_txt.parent.mkdir(parents=True, exist_ok=True)

    columnas = [
        "archivo", "tabla", "leidas", "limpias", "quitadas",
        "t_leer_ms", "t_raw_ms", "t_limpieza_ms", "t_proc_ms", "total_ms",
        "tamano_raw", "tamano_proc", "salida_raw", "salida",
    ]
    with open(ruta_csv, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=columnas)
        w.writeheader()
        for r in resultados:
            w.writerow({k: r.get(k, "") for k in columnas})

    def fmt(v, dec=1):
        return "-" if v is None else f"{v:.{dec}f}"

    total = sum(r["total_ms"] for r in resultados)
    lineas = []
    lineas.append("=" * 100)
    lineas.append("REPORTE DE TIEMPO DE RESPUESTA ETL - etl_nuevo")
    lineas.append("=" * 100)
    lineas.append(f"Fecha           : {entorno['fecha']}")
    lineas.append(f"Equipo          : {entorno['host']}")
    lineas.append(f"Sistema         : {entorno['sistema']}")
    lineas.append(f"Procesador      : {entorno['procesador']}")
    lineas.append(f"Python / pandas : {entorno['python']} / {entorno['pandas']}")
    lineas.append(f"Archivos        : {', '.join(r['archivo'] for r in resultados)}")
    lineas.append("")
    lineas.append("TIEMPO DE RESPUESTA POR ARCHIVO (milisegundos)")
    lineas.append("-" * 100)
    lineas.append(
        f"{'Archivo':22} {'Tabla':24} {'Filas':>7} {'Leer':>8} {'Raw':>8} "
        f"{'Limpia':>8} {'Proc':>8} {'Total':>9}"
    )
    for r in resultados:
        lineas.append(
            f"{r['archivo']:22} {r['tabla']:24} {r['leidas']:>7} "
            f"{fmt(r['t_leer_ms']):>8} {fmt(r['t_raw_ms']):>8} "
            f"{fmt(r['t_limpieza_ms']):>8} {fmt(r['t_proc_ms']):>8} "
            f"{fmt(r['total_ms']):>9}"
        )
    lineas.append("-" * 100)
    lineas.append(f"{'TOTAL':<91}{fmt(total):>9}")
    lineas.append("")
    lineas.append("SALIDAS GENERADAS")
    lineas.append("-" * 100)
    for r in resultados:
        lineas.append(f"{r['archivo']}  ({r['leidas']} filas leidas / {r['limpias']} limpias)")
        lineas.append(f"  raw      : {r['salida_raw']} ({r['tamano_raw']} bytes)")
        lineas.append(f"  processed: {r['salida']} ({r['tamano_proc']} bytes)")
    lineas.append("")
    lineas.append(f"CSV de metricas : {ruta_csv}")
    lineas.append(f"Reporte (txt)   : {ruta_txt}")
    lineas.append("=" * 100)
    texto = "\n".join(lineas)
    ruta_txt.write_text(texto, encoding="utf-8")
    return texto


def main():
    print("=" * 74)
    print("ETL INTERACTIVO")
    print("El proceso NO comienza hasta que indiques que archivos procesar.")
    print(f"Fecha: {datetime.now():%Y-%m-%d %H:%M:%S}")
    print("=" * 74)

    disponibles = listar_disponibles()
    if disponibles:
        print("\nArchivos CSV disponibles:")
        for ruta in disponibles:
            print(f"  - {ruta}")
    else:
        print("\nNo se encontraron archivos CSV en el proyecto.")

    try:
        entrada = input(
            "\nQue archivos quieres procesar? (nombre o ruta, separados por coma)\n> "
        ).strip()
    except (EOFError, KeyboardInterrupt):
        print("\nCancelado. No se ejecuto ningun proceso.")
        return

    if not entrada:
        print("No especificaste ningun archivo. El ETL NO se ejecuta.")
        return

    rutas: list[Path] = []
    for parte in entrada.split(","):
        parte = parte.strip()
        if not parte:
            continue
        resuelta = resolver_archivo(parte)
        if resuelta is None:
            print(f"ERROR: no se encontro '{parte}'. Se omite.")
        else:
            rutas.append(resuelta)

    if not rutas:
        print("Ningun archivo valido. El ETL NO se ejecuta.")
        return

    print(f"\n>>> Archivos a procesar: {', '.join(r.name for r in rutas)}")
    print(">>> Iniciando proceso de ETL...")

    resultados: list[dict] = []
    try:
        for ruta in rutas:
            resultados.append(procesar(ruta))
    except KeyboardInterrupt:
        print("\nETL interrumpido por el usuario.")

    print("\n" + "=" * 74)
    print("RESUMEN DEL ETL")
    print("=" * 74)
    print(
        f"{'Archivo':30} {'Tabla':26} {'Leidas':>8} {'Limpias':>8} "
        f"{'Quitadas':>9} {'Total ms':>10}"
    )
    print("-" * 74)
    for r in resultados:
        print(
            f"{r['archivo']:30} {r['tabla']:26} {r['leidas']:>8} {r['limpias']:>8} "
            f"{r['quitadas']:>9} {r['total_ms']:>10.1f}"
        )
    print("-" * 74)
    if resultados:
        print(f"Salidas: {RAW_DIR} y {PROCESSED_DIR}")
        for r in resultados:
            print(f"  - {Path(r['salida_raw']).name}")
            print(f"  - {Path(r['salida']).name}")

        sello = datetime.now().strftime("%Y%m%d_%H%M%S")
        ruta_txt = LOG_DIR / f"reporte_etl_{sello}.txt"
        ruta_csv = LOG_DIR / f"rendimiento_etl_{sello}.csv"
        texto = escribir_reporte(resultados, info_entorno(), ruta_txt, ruta_csv)
        print("\n" + texto)
        print("\nTiempo de respuesta guardado en:")
        print(f"  {ruta_txt}")
        print(f"  {ruta_csv}")
    print(f"\n[{datetime.now():%Y-%m-%d %H:%M:%S}] ETL finalizado.")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Ejecuta todos los experimentos (uno a la vez) y guarda los resultados en results/*.csv.

Antes:  make          (compila bin/knapsack, bin/coin_change y bin/lcs)
Uso:    python3 scripts/run_experiments.py [knapsack|coin_change|lcs ...]
"""
import csv
import os
import subprocess
import sys
import time

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIN = os.path.join(RAIZ, "bin")
OUT = os.path.join(RAIZ, "results")
os.makedirs(OUT, exist_ok=True)

COLUMNAS = ["experimento", "problema", "version", "p1", "p2", "semilla", "reps", "mediana_ms",
            "resultado", "llamadas", "pila_bytes", "heap_pico_bytes", "vmhwm_kb"]
TIMEOUT_S = 300

# Monedas del problema del cambio
MONEDAS = "1,5,10,25,50"


def correr(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=TIMEOUT_S)
    if r.returncode != 0:
        sys.exit(f"ERROR {cmd}: {r.stderr.strip()}")
    return r.stdout.strip().split(",")


def guardar(nombre, filas):
    with open(os.path.join(OUT, nombre), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(COLUMNAS)
        w.writerows(filas)


def reps_para(tiempo_estimado_ms):
    """Más repeticiones cuando la corrida es muy rápida."""
    if tiempo_estimado_ms < 1:
        return 101
    if tiempo_estimado_ms < 50:
        return 21
    if tiempo_estimado_ms < 500:
        return 5
    return 3


def knapsack():
    filas = []
    def unir(exp, ver, n, W, reps, semilla):
        t0 = time.time()
        r = correr([f"{BIN}/knapsack", ver, str(n), str(W), str(reps), str(semilla)])
        print("KS", exp, r[1:], f"({time.time() - t0:.1f}s)", flush=True)
        filas.append([exp, "knapsack", ver, n, W, semilla, *r[4:]])
    # A: las cuatro versiones con n pequeño (la ingenua es exponencial), W = 1000
    for n in (10, 15, 20, 25, 28, 30, 32):
        unir("A_pequeno", "naive", n, 1000, 1 if n > 20 else 5, 1)
        for v in ("memo", "tab", "tab1d"):
            unir("A_pequeno", v, n, 1000, 101, 1)
    # B: crecimiento con n (W = 10000)
    for n in (100, 250, 500, 1000, 2000, 4000):
        for v in ("memo", "tab", "tab1d"):
            unir("B_escala_n", v, n, 10000, 5 if n >= 1000 else 21, 1)
    # C: crecimiento con W (n = 1000)
    for W in (1000, 5000, 10000, 25000, 50000):
        for v in ("memo", "tab", "tab1d"):
            unir("C_escala_W", v, 1000, W, 5, 1)
    guardar("knapsack.csv", filas)


def coin_change():
    filas = []
    def unir(exp, ver, monto, reps):
        t0 = time.time()
        r = correr([f"{BIN}/coin_change", ver, str(monto), MONEDAS, str(reps)])
        print("CC", exp, r[1:], f"({time.time() - t0:.1f}s)", flush=True)
        # el cambio no usa semilla: se deja 0
        filas.append([exp, "coin_change", ver, monto, r[3], 0, *r[4:]])
    for a in (10, 20, 30, 40, 50, 60, 70):
        unir("A_pequeno", "naive", a, 1 if a > 40 else 5)
        for v in ("memo", "tab"):
            unir("A_pequeno", v, a, 101)
    for a in (100, 1000, 10**4, 10**5, 10**6, 10**7):
        for v in ("memo", "tab"):
            unir("B_escala_monto", v, a, 101 if a <= 10**4 else (5 if a <= 10**6 else 3))
    guardar("coin_change.csv", filas)


def lcs():
    filas = []
    def unir(exp, prob, ver, n, reps, semilla):
        t0 = time.time()
        r = correr([f"{BIN}/lcs", prob, ver, str(n), str(n), str(reps), str(semilla)])
        print("LCS", exp, r[:2], n, r[5:7], f"({time.time() - t0:.1f}s)", flush=True)
        filas.append([exp, prob, ver, n, n, semilla, *r[4:]])
    tam_naive = {"lcsq": (8, 12, 16, 20, 22, 24), "lcs": (6, 8, 10, 12, 14, 15, 16)}
    for prob in ("lcsq", "lcs"):
        for n in tam_naive[prob]:
            for semilla in (1, 2, 3):
                unir("A_pequeno", prob, "naive", n, 1, semilla)
                for v in ("memo", "tab", "tab2row"):
                    unir("A_pequeno", prob, v, n, 101, semilla)
        for n in (100, 250, 500, 1000, 2000, 4000):
            for v in ("memo", "tab", "tab2row"):
                unir("B_escala", prob, v, n, 5 if n >= 1000 else 21, 1)
    guardar("lcs.csv", filas)


if __name__ == "__main__":
    pedidos = sys.argv[1:] or ["knapsack", "coin_change", "lcs"]
    for p in pedidos:
        {"knapsack": knapsack, "coin_change": coin_change, "lcs": lcs}[p]()
    print("LISTO", flush=True)

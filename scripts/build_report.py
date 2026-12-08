#!/usr/bin/env python3
"""Genera las gráficas y el reporte PDF a partir de results/*.csv.

Uso:  python3 scripts/build_report.py
Salida: report/Reporte_Programacion_Dinamica.pdf  (y report/fig_*.png)
"""
import csv
import os
import statistics as st

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

from reportlab.lib import colors
from reportlab.lib.enums import TA_JUSTIFY, TA_CENTER
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
                                Image, KeepTogether)

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(RAIZ, "results")
REP = os.path.join(RAIZ, "report")
os.makedirs(REP, exist_ok=True)


# ------------------------------------------------------------------ datos
def leer(nombre):
    with open(os.path.join(RES, nombre)) as f:
        filas = list(csv.DictReader(f))
    for r in filas:
        r["p1"], r["p2"] = int(r["p1"]), int(r["p2"])
        r["t"] = float(r["mediana_ms"])
        r["calls"] = int(r["llamadas"])
        r["pila"] = int(r["pila_bytes"])
        r["heap"] = int(r["heap_pico_bytes"])
        r["rss"] = int(r["vmhwm_kb"]) * 1024
        r["mem"] = r["heap"] + r["pila"]      # memoria propia del algoritmo: heap pedido + pila
    return filas


KS = leer("knapsack.csv")
CC = leer("coin_change.csv")
LC = leer("lcs.csv")


def sel(filas, **kw):
    return [r for r in filas if all(r[k] == v for k, v in kw.items())]


def uno(filas, **kw):
    r = sel(filas, **kw)
    assert len(r) == 1, (kw, len(r))
    return r[0]


def med(filas, campo, **kw):
    """Mediana de un campo sobre las semillas."""
    return st.median(r[campo] for r in sel(filas, **kw))


def fms(x):
    if x < 0.001:
        return f"{x:.5f}"
    if x < 0.01:
        return f"{x:.4f}"
    if x < 1:
        return f"{x:.3f}"
    if x < 100:
        return f"{x:.2f}"
    if x < 10000:
        return f"{x:,.1f}"
    return f"{x:,.0f}"


def fnum(x):
    return f"{int(x):,}"


def fmem(b):
    if b == 0:
        return "0"
    if b < 1024:
        return f"{b} B"
    if b < 1048576:
        return f"{b / 1024:.1f} KiB"
    return f"{b / 1048576:.1f} MiB"


# ------------------------------------------------------------------ gráficas
C = {"naive": "#257de0", "memo": "#f47230", "tab": "#00b894", "alt": "#f2a600"}
INK, INK2, GRID = "#191919", "#666666", "#e3e3e3"
plt.rcParams.update({"font.size": 8.5, "axes.edgecolor": GRID, "axes.labelcolor": INK2,
                     "xtick.color": INK2, "ytick.color": INK2, "text.color": INK})
NOMBRE = {"naive": "Ingenua", "memo": "Memoización", "tab": "Tabulación", "tab1d": "Tabulación 1 renglón",
          "tab2row": "Tabulación 2 renglones"}
COLOR = {"naive": C["naive"], "memo": C["memo"], "tab": C["tab"], "tab1d": C["alt"], "tab2row": C["alt"]}
FMT = FuncFormatter(lambda v, _: f"{v:g}")


def panel(ax, series, xlabel, ylabel, titulo, xlog=False, ylog=True):
    for ver, xs, ys in series:
        ax.plot(xs, ys, color=COLOR[ver], lw=2, marker="o", ms=5, label=NOMBRE[ver],
                markeredgecolor="white", markeredgewidth=0.9)
    if xlog:
        ax.set_xscale("log")
    if ylog:
        ax.set_yscale("log")
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.set_title(titulo, fontsize=9, color=INK)
    ax.yaxis.set_major_formatter(FMT)
    ax.xaxis.set_major_formatter(FMT)
    ax.grid(True, color=GRID, linewidth=0.7)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.legend(frameon=False, fontsize=7.5)


def figura(nombre, paneles, alto=3.0):
    fig, axes = plt.subplots(1, len(paneles), figsize=(6.8 if len(paneles) > 1 else 3.6, alto), dpi=200, squeeze=False)
    axes = axes[0]
    for ax, args in zip(axes, paneles):
        panel(ax, *args)
    fig.tight_layout()
    ruta = os.path.join(REP, nombre)
    fig.savefig(ruta)
    plt.close(fig)
    return ruta


def serie(filas, vers, xcampo, ycampo="t", agg=None, **kw):
    out = []
    for v in vers:
        rs = sel(filas, version=v, **kw)
        xs = sorted({r[xcampo] for r in rs})
        ys = []
        for x in xs:
            vals = [r[ycampo] for r in rs if r[xcampo] == x]
            ys.append(st.median(vals))
        out.append((v, xs, ys))
    return out


f_ks = figura("fig_mochila.png", [
    (serie(KS, ["naive", "memo", "tab", "tab1d"], "p1", experimento="A_pequeno"),
     "n (objetos), W = 1000", "tiempo (ms)", "Versiones pequeñas"),
    (serie(KS, ["memo", "tab", "tab1d"], "p1", experimento="B_escala_n"),
     "n (objetos), W = 10 000", "tiempo (ms)", "Crecimiento con n", True),
])
f_cc = figura("fig_cambio.png", [
    (serie(CC, ["naive", "memo", "tab"], "p1", experimento="A_pequeno"),
     "monto", "tiempo (ms)", "Versiones pequeñas"),
    (serie(CC, ["memo", "tab"], "p1", experimento="B_escala_monto"),
     "monto", "tiempo (ms)", "Crecimiento con el monto", True),
])
f_cc_mem = figura("fig_cambio_mem.png", [
    (serie(CC, ["memo", "tab"], "p1", "mem", experimento="B_escala_monto"),
     "monto", "memoria propia (bytes)", "Heap + pila", True),
], alto=2.8)
f_lcs_a = figura("fig_lcs_pequeno.png", [
    (serie(LC, ["naive", "memo", "tab", "tab2row"], "p1", problema="lcsq", experimento="A_pequeno"),
     "longitud n de cada cadena", "tiempo (ms)", "LCSq (subsecuencia)"),
    (serie(LC, ["naive", "memo", "tab", "tab2row"], "p1", problema="lcs", experimento="A_pequeno"),
     "longitud n de cada cadena", "tiempo (ms)", "LCS (subcadena)"),
])
f_lcs_b = figura("fig_lcs_escala.png", [
    (serie(LC, ["memo", "tab", "tab2row"], "p1", problema="lcsq", experimento="B_escala"),
     "longitud n de cada cadena", "tiempo (ms)", "LCSq (subsecuencia)", True),
    (serie(LC, ["memo", "tab", "tab2row"], "p1", problema="lcs", experimento="B_escala"),
     "longitud n de cada cadena", "tiempo (ms)", "LCS (subcadena)", True),
])

# ------------------------------------------------------------------ estilos
ss = getSampleStyleSheet()
body = ParagraphStyle("b", parent=ss["Normal"], fontName="Helvetica", fontSize=9.6, leading=13.6,
                      alignment=TA_JUSTIFY, spaceAfter=7)
title = ParagraphStyle("t", parent=ss["Title"], fontName="Helvetica-Bold", fontSize=17, leading=21, spaceAfter=3)
sub = ParagraphStyle("s", parent=body, alignment=TA_CENTER, textColor=colors.HexColor("#666666"), spaceAfter=10)
h1 = ParagraphStyle("h1", parent=ss["Heading1"], fontName="Helvetica-Bold", fontSize=12.5, leading=16,
                    spaceBefore=10, spaceAfter=5, textColor=colors.HexColor("#191919"))
cap = ParagraphStyle("c", parent=body, fontName="Helvetica-Oblique", fontSize=8.2, leading=10.5,
                     textColor=colors.HexColor("#444444"), spaceAfter=3, spaceBefore=4)


def tabla(filas, anchos, negritas=None):
    t = Table(filas, colWidths=anchos, repeatRows=1)
    est = [("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"), ("FONTSIZE", (0, 0), (-1, -1), 7.8),
           ("ALIGN", (0, 0), (-1, -1), "RIGHT"), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
           ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#efefef")),
           ("LINEBELOW", (0, 0), (-1, 0), 0.8, colors.HexColor("#999999")),
           ("LINEBELOW", (0, 1), (-1, -1), 0.4, colors.HexColor("#dddddd")),
           ("TOPPADDING", (0, 0), (-1, -1), 2.6), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.6)]
    t.setStyle(TableStyle(est))
    return t


def bloque(caption, tbl):
    return KeepTogether([Paragraph(caption, cap), tbl, Spacer(1, 7)])


def figura_pdf(ruta, ancho, alto, caption):
    return KeepTogether([Image(ruta, width=ancho * inch, height=alto * inch), Paragraph(caption, cap),
                         Spacer(1, 4)])


P = []
P.append(Paragraph("Programación dinámica: mochila, cambio, LCSq y LCS", title))
P.append(Paragraph("Recursividad ingenua, memoización y tabulación — reporte de resultados", sub))

# ============================================================ metodología
P.append(Paragraph("Metodología", h1))
P.append(Paragraph(
    "Los cuatro problemas se programaron en C (C11) y se compilaron con gcc 13.3 y -O2; cada uno en tres "
    "versiones: recursión ingenua, memoización (la misma recursión con una tabla de resultados) y "
    "tabulación ascendente. Además se incluyó una variante de tabulación con memoria reducida (un renglón "
    "para la mochila, dos para LCSq y LCS). Cada versión se probó contra casos conocidos y contra las demás "
    "versiones en 300 instancias aleatorias pequeñas por problema (<i>make test</i>); las tabulaciones "
    "completas también reconstruyen la solución (objetos, monedas, subsecuencia o subcadena) y esa "
    "reconstrucción se validó. Los experimentos corrieron uno a la vez en una máquina virtual Linux con 2 "
    "núcleos y 8 GB de RAM. El tiempo es la mediana de varias repeticiones medida con CLOCK_MONOTONIC "
    "(una sola repetición en las corridas ingenuas de más de un segundo). Como memoria propia del algoritmo "
    "se reporta el pico de bytes pedidos con malloc más los bytes de pila usados por la recursión, medidos "
    "con una sonda en cada llamada; también se cuenta el número de llamadas recursivas. Como la recursión "
    "puede ser muy profunda, todo corre en un hilo con 1 GiB de pila. Datos: pesos y valores de la mochila "
    "aleatorios en [1, 100]; monedas {1, 5, 10, 25, 50}; cadenas aleatorias sobre {A, C, G, T}. Los "
    "tamaños de la versión ingenua se limitaron a lo que termina en unos 20 s.", body))

# ============================================================ mochila
P.append(Paragraph("Problema de la mochila 0/1", h1))
P.append(Paragraph(
    "Dados n objetos con peso y valor, se busca el valor máximo con peso total a lo más W, usando cada objeto "
    "una vez. La recurrencia es f(i, c) = max(f(i−1, c), v<sub>i</sub> + f(i−1, c−w<sub>i</sub>)). La versión "
    "ingenua la evalúa tal cual (O(2<super>n</super>)); la memoización guarda f(i, c) en una tabla "
    "(n+1)×(W+1); la tabulación llena esa tabla por renglones, y la variante de un renglón conserva solo "
    "f(i−1, ·) recorriendo la capacidad de mayor a menor.", body))

hdr = ["n", "Ingenua\n(ms)", "Memo\n(ms)", "Tab.\n(ms)", "Tab. 1 reng.\n(ms)", "Llamadas\ningenua", "Llamadas\nmemo"]
filas = [hdr]
for n in (10, 15, 20, 25, 28, 30, 32):
    g = lambda v: uno(KS, experimento="A_pequeno", version=v, p1=n)
    filas.append([str(n), fms(g("naive")["t"]), fms(g("memo")["t"]), fms(g("tab")["t"]), fms(g("tab1d")["t"]),
                  fnum(g("naive")["calls"]), fnum(g("memo")["calls"])])
P.append(bloque("Tabla 1. Mochila con W = 1000: tiempo (mediana) y llamadas recursivas.",
                tabla(filas, [0.45 * inch, 0.9 * inch, 0.75 * inch, 0.75 * inch, 0.95 * inch, 1.2 * inch, 0.9 * inch])))

k32 = {v: uno(KS, experimento="A_pequeno", version=v, p1=32) for v in ("naive", "memo", "tab", "tab1d")}
crec = (uno(KS, experimento="A_pequeno", version="naive", p1=30)["t"] /
        uno(KS, experimento="A_pequeno", version="naive", p1=25)["t"]) ** (1 / 5)
P.append(Paragraph(
    f"La versión ingenua hace casi 2<super>n+1</super> llamadas (2 047 con n = 10 y 2 097 151 con n = 20, "
    f"exactamente 2<super>n+1</super>−1; desde n = 25 la poda por peso las reduce un poco) y su tiempo se "
    f"multiplica por {crec:.1f} con cada objeto adicional. Con n = 32 tarda {fms(k32['naive']['t']/1000)} s "
    f"contra {fms(k32['memo']['t'])} ms de la memoización ({k32['naive']['t']/k32['memo']['t']:,.0f} veces) y "
    f"{fms(k32['tab']['t'])} ms de la tabulación ({k32['naive']['t']/k32['tab']['t']:,.0f} veces). La "
    f"memoización reduce las {fnum(k32['naive']['calls'])} llamadas a {fnum(k32['memo']['calls'])}, "
    f"aproximadamente n·W = 32 000: cada subproblema (i, c) se resuelve una sola vez.", body))
P.append(figura_pdf(f_ks, 6.4, 2.83, "Figura 1. Mochila: tiempo por versión. A la izquierda, n pequeño con W = 1000 "
                    "(escala logarítmica en y; la ingenua crece exponencialmente); a la derecha, n grande con "
                    "W = 10 000 sin la ingenua (ambos ejes logarítmicos)."))

hdr = ["n", "Memo\n(ms)", "Tab.\n(ms)", "Tab. 1 reng.\n(ms)", "Memo:\nheap + pila", "Tab.:\nheap", "Tab. 1 reng.:\nheap"]
filas = [hdr]
for n in (100, 250, 500, 1000, 2000, 4000):
    g = lambda v: uno(KS, experimento="B_escala_n", version=v, p1=n)
    filas.append([f"{n:,}", fms(g("memo")["t"]), fms(g("tab")["t"]), fms(g("tab1d")["t"]),
                  fmem(g("memo")["mem"]), fmem(g("tab")["mem"]), fmem(g("tab1d")["mem"])])
P.append(bloque("Tabla 2. Mochila con W = 10 000 y n creciente: tiempo y memoria propia.",
                tabla(filas, [0.5 * inch, 0.8 * inch, 0.8 * inch, 1.0 * inch, 1.1 * inch, 1.0 * inch, 1.1 * inch])))

b = {v: uno(KS, experimento="B_escala_n", version=v, p1=1000) for v in ("memo", "tab", "tab1d")}
b4 = {v: uno(KS, experimento="B_escala_n", version=v, p1=4000) for v in ("memo", "tab", "tab1d")}
w1 = uno(KS, experimento="C_escala_W", version="tab1d", p2=1000)
w50 = uno(KS, experimento="C_escala_W", version="tab1d", p2=50000)
t25 = uno(KS, experimento="C_escala_W", version="tab", p2=25000)
t10 = uno(KS, experimento="C_escala_W", version="tab", p2=10000)
P.append(Paragraph(
    f"Entre las versiones polinomiales, la tabulación es mucho más rápida que la memoización: con n = 1000 y "
    f"W = 10 000 tarda {fms(b['tab']['t'])} ms contra {fms(b['memo']['t'])} ms ("
    f"{b['memo']['t']/b['tab']['t']:.1f} veces). Hacen el mismo trabajo útil, pero la memoización paga una "
    f"llamada por subproblema (aquí {fnum(b['memo']['calls'])}), recorre la tabla en un orden menos "
    f"regular y debe inicializarla con −1. Su pila crece con n (unos 80 bytes por nivel: "
    f"{fmem(b4['memo']['pila'])} con n = 4000), pero esa profundidad es pequeña frente a la tabla. "
    f"La variante de un renglón es aún más rápida ({b['tab']['t']/b['tab1d']['t']:.1f} veces sobre la tabla "
    f"completa en n = 1000) y necesita {fmem(b4['tab1d']['mem'])} en lugar de {fmem(b4['tab']['mem'])} con "
    f"n = 4000, pero ya no puede reconstruir qué objetos se eligieron. Al crecer W con n = 1000, el tiempo de "
    f"la variante de un renglón sube casi proporcionalmente ({fms(w1['t'])} ms con W = 1000 y {fms(w50['t'])} "
    f"ms con W = 50 000, 50 veces más W y {w50['t']/w1['t']:.0f} veces más tiempo). La tabulación completa se "
    f"degrada más: con W = 25 000 ya tarda {t25['t']/t10['t']:.1f} veces lo de W = 10 000 (se esperaba "
    f"2.5); es probable que la tabla de unos 100 MB deje de caber en caché.", body))

# ============================================================ cambio
P.append(Paragraph("Problema del cambio", h1))
P.append(Paragraph(
    "Se busca el mínimo número de monedas de un conjunto dado que suman un monto a (o −1 si es imposible). La "
    "recurrencia es f(a) = 1 + min<sub>j</sub> f(a − c<sub>j</sub>), con f(0) = 0. Un algoritmo voraz falla en "
    "casos como monedas {1, 3, 4} y monto 6 (voraz: 4+1+1; óptimo: 3+3); este caso está en las pruebas. La "
    "versión ingenua explora todas las secuencias de monedas posibles; la memoización guarda f(a) en un "
    "arreglo y la tabulación lo llena de 1 hasta a.", body))

hdr = ["Monto", "Ingenua\n(ms)", "Llamadas\ningenua", "Memo\n(ms)", "Llamadas\nmemo", "Tab.\n(ms)"]
filas = [hdr]
for a in (10, 20, 30, 40, 50, 60, 70):
    g = lambda v: uno(CC, experimento="A_pequeno", version=v, p1=a)
    filas.append([str(a), fms(g("naive")["t"]), fnum(g("naive")["calls"]), fms(g("memo")["t"]),
                  fnum(g("memo")["calls"]), fms(g("tab")["t"])])
P.append(bloque("Tabla 3. Cambio con monedas {1, 5, 10, 25, 50}: montos pequeños.",
                tabla(filas, [0.7 * inch, 1.0 * inch, 1.3 * inch, 0.9 * inch, 1.0 * inch, 0.9 * inch])))

c70 = {v: uno(CC, experimento="A_pequeno", version=v, p1=70) for v in ("naive", "memo", "tab")}
c60 = uno(CC, experimento="A_pequeno", version="naive", p1=60)
P.append(Paragraph(
    f"La versión ingenua crece exponencialmente en el monto: cada 10 unidades más multiplican las llamadas por "
    f"unas {c70['naive']['calls']/c60['calls']:.0f} (de {fnum(c60['calls'])} con 60 a {fnum(c70['naive']['calls'])} "
    f"con 70) y el tiempo llega a {fms(c70['naive']['t']/1000)} s, contra "
    f"{fms(c70['memo']['t'])} ms de la memoización y {fms(c70['tab']['t'])} ms de la tabulación. La causa es que "
    f"la ingenua recalcula una y otra vez los mismos montos intermedios; con memoización las llamadas son "
    f"{fnum(c70['memo']['calls'])}, del orden de a·k.", body))
P.append(figura_pdf(f_cc, 6.4, 2.83, "Figura 2. Cambio: tiempo por versión. A la izquierda, montos pequeños (escala "
                    "logarítmica en y); a la derecha, montos hasta 10<super>7</super> sin la ingenua (ambos ejes "
                    "logarítmicos)."))

hdr = ["Monto", "Memo\n(ms)", "Tab.\n(ms)", "Pila\nmemo", "Heap\n(ambas)", "VmHWM\nmemo", "VmHWM\ntab."]
filas = [hdr]
for a in (100, 1000, 10**4, 10**5, 10**6, 10**7):
    m_, t_ = (uno(CC, experimento="B_escala_monto", version=v, p1=a) for v in ("memo", "tab"))
    filas.append([f"{a:,}", fms(m_["t"]), fms(t_["t"]), fmem(m_["pila"]), fmem(m_["heap"]),
                  fmem(m_["rss"]), fmem(t_["rss"])])
P.append(bloque("Tabla 4. Cambio con montos grandes: tiempo y memoria. VmHWM es la memoria residente máxima del "
                "proceso (incluye unos 1.9 MiB base).",
                tabla(filas, [0.9 * inch, 0.85 * inch, 0.85 * inch, 0.95 * inch, 0.95 * inch, 0.95 * inch, 0.95 * inch])))

m7 = uno(CC, experimento="B_escala_monto", version="memo", p1=10**7)
t7 = uno(CC, experimento="B_escala_monto", version="tab", p1=10**7)
marco = m7["pila"] / 10**7
limite = int(8 * 1048576 / marco)
P.append(Paragraph(
    f"Con montos grandes se ve el costo oculto de la memoización: la recursión llega a una profundidad igual al "
    f"monto (por la moneda de 1), a unos {marco:.0f} bytes por nivel. Con a = 10<super>7</super> la pila usa "
    f"{fmem(m7['pila'])} y la memoria residente máxima es {fmem(m7['rss'])}, contra {fmem(t7['rss'])} de la "
    f"tabulación ({m7['rss']/t7['rss']:.0f} veces más); el tiempo es {m7['t']/t7['t']:.1f} veces mayor "
    f"({fms(m7['t'])} ms contra {fms(t7['t'])} ms). Estas corridas fueron posibles porque el programa usa una pila "
    f"de 1 GiB; con el límite habitual de 8 MiB la memoización se quedaría sin pila alrededor de a ≈ "
    f"{limite:,} (estimación a partir de los bytes por nivel medidos). La tabulación no tiene ese límite.", body))
P.append(figura_pdf(f_cc_mem, 3.3, 1.97, "Figura 3. Cambio: memoria propia (heap + pila) según el monto, ambos ejes "
                    "logarítmicos."))

# ============================================================ LCSq y LCS
P.append(Paragraph("Subsecuencia y subcadena común más larga", h1))
P.append(Paragraph(
    "Dadas dos cadenas a (longitud m) y b (longitud n), LCSq es la longitud de la subsecuencia común más larga "
    "(sus caracteres no tienen que ser contiguos) y LCS la de la subcadena común más larga (contigua). Para LCSq "
    "la recurrencia es f(i, j) = 1 + f(i−1, j−1) si a<sub>i</sub> = b<sub>j</sub> y max(f(i−1, j), f(i, j−1)) en "
    "otro caso. Para LCS, la versión ingenua usa la recursión de tres ramas g(i, j, c) con un contador c de la "
    "racha de coincidencias, que tiene más de 4 veces más llamadas por carácter agregado. Memoizar g(i, j, c) "
    "costaría O(m·n·min(m, n)) de memoria, así que la memoización y la tabulación usan la formulación estándar: "
    "h(i, j) es la longitud del sufijo común que termina en a<sub>i</sub> y b<sub>j</sub> (h = 1 + h(i−1, j−1) si "
    "los caracteres coinciden y 0 en otro caso) y la respuesta es el máximo de h. Esta diferencia de "
    "formulación solo afecta a la versión ingenua de LCS.", body))

hdr = ["n = m", "Ingenua\n(ms)", "Llamadas\ningenua", "Memo\n(ms)", "Tab.\n(ms)", "Tab. 2 reng.\n(ms)"]


def tabla_lcs(prob, tams):
    filas = [hdr]
    for n in tams:
        g = lambda v, c: med(LC, c, problema=prob, experimento="A_pequeno", version=v, p1=n)
        filas.append([str(n), fms(g("naive", "t")), fnum(g("naive", "calls")), fms(g("memo", "t")),
                      fms(g("tab", "t")), fms(g("tab2row", "t"))])
    return tabla(filas, [0.7 * inch, 1.0 * inch, 1.3 * inch, 0.9 * inch, 0.9 * inch, 1.1 * inch])


P.append(bloque("Tabla 5. LCSq con cadenas de longitud n: mediana sobre 3 semillas.",
                tabla_lcs("lcsq", (8, 12, 16, 20, 22, 24))))
P.append(bloque("Tabla 6. LCS (subcadena) con cadenas de longitud n: mediana sobre 3 semillas.",
                tabla_lcs("lcs", (6, 8, 10, 12, 14, 15, 16))))

q = lambda v, n, c="t": med(LC, c, problema="lcsq", experimento="A_pequeno", version=v, p1=n)
s = lambda v, n, c="t": med(LC, c, problema="lcs", experimento="A_pequeno", version=v, p1=n)
lo22 = min(r["calls"] for r in sel(LC, problema="lcsq", experimento="A_pequeno", version="naive", p1=22))
hi22 = max(r["calls"] for r in sel(LC, problema="lcsq", experimento="A_pequeno", version="naive", p1=22))
P.append(Paragraph(
    f"Ambas versiones ingenuas son exponenciales, pero LCS lo es mucho más: con n = 16 hace "
    f"{fnum(s('naive', 16, 'calls'))} llamadas ({fms(s('naive', 16)/1000)} s) mientras que LCSq hace solo "
    f"{fnum(q('naive', 16, 'calls'))} ({fms(q('naive', 16))} ms), porque en LCSq una coincidencia evita ramificar. "
    f"Por eso el costo de LCSq depende mucho de la instancia: con n = 22, las tres semillas dieron entre "
    f"{fnum(lo22)} y {fnum(hi22)} llamadas. En cambio, memoización y tabulación resuelven n = 24 en "
    f"{fms(q('memo', 24))} y {fms(q('tab', 24))} ms, con a lo más ≈ m·n llamadas ({fnum(q('memo', 24, 'calls'))} "
    f"con n = 24 en LCSq; {fnum(s('memo', 16, 'calls'))} con n = 16 en LCS).", body))
P.append(figura_pdf(f_lcs_a, 6.4, 2.83, "Figura 4. LCSq y LCS: tiempo por versión con cadenas cortas (escala "
                    "logarítmica en y, mediana sobre 3 semillas)."))

hdr = ["n = m", "LCSq\nmemo (ms)", "LCSq\ntab. (ms)", "LCSq\n2 reng. (ms)", "LCS\nmemo (ms)", "LCS\ntab. (ms)",
       "LCS\n2 reng. (ms)", "Tab.\ncompleta", "2 renglones"]
filas = [hdr]
for n in (100, 250, 500, 1000, 2000, 4000):
    g = lambda p, v: uno(LC, problema=p, experimento="B_escala", version=v, p1=n)
    filas.append([f"{n:,}", fms(g("lcsq", "memo")["t"]), fms(g("lcsq", "tab")["t"]), fms(g("lcsq", "tab2row")["t"]),
                  fms(g("lcs", "memo")["t"]), fms(g("lcs", "tab")["t"]), fms(g("lcs", "tab2row")["t"]),
                  fmem(g("lcsq", "tab")["mem"]), fmem(g("lcsq", "tab2row")["mem"])])
P.append(bloque("Tabla 7. LCSq y LCS con cadenas largas: tiempo (mediana) y memoria propia (la misma en LCSq y LCS).",
                tabla(filas, [0.5 * inch, 0.78 * inch, 0.78 * inch, 0.85 * inch, 0.78 * inch, 0.78 * inch,
                              0.85 * inch, 0.75 * inch, 0.75 * inch])))

L = lambda p, v, c="t": uno(LC, problema=p, experimento="B_escala", version=v, p1=4000)[c]
P.append(Paragraph(
    f"Con cadenas de 4000 caracteres (16 millones de celdas), en LCSq la tabulación tarda {fms(L('lcsq','tab'))} ms "
    f"y la memoización {fms(L('lcsq','memo'))} ms ({L('lcsq','memo')/L('lcsq','tab'):.1f} veces más); en LCS la "
    f"diferencia es de {L('lcs','memo')/L('lcs','tab'):.1f} veces ({fms(L('lcs','memo'))} contra "
    f"{fms(L('lcs','tab'))} ms). La memoización de LCSq además usa una pila profunda ({fmem(L('lcsq','memo','pila'))}, "
    f"del orden de m+n niveles), mientras que la de LCS casi no usa pila ({L('lcs','memo','pila')} bytes) porque "
    f"su recursión solo avanza por una diagonal mientras haya coincidencias. La variante de dos renglones reduce "
    f"la memoria de {fmem(L('lcsq','tab','mem'))} a {fmem(L('lcsq','tab2row','mem'))} y, de hecho, es la más "
    f"rápida ({fms(L('lcsq','tab2row'))} ms en LCSq y {fms(L('lcs','tab2row'))} ms en LCS) porque recorre un "
    f"conjunto de datos pequeño que cabe en caché; su costo es que ya no permite reconstruir la subsecuencia o "
    f"subcadena.", body))
P.append(figura_pdf(f_lcs_b, 6.4, 2.83, "Figura 5. LCSq y LCS con cadenas largas: tiempo por versión (ambos ejes "
                    "logarítmicos)."))

# ============================================================ comparación
P.append(Paragraph("Comparación general y conclusiones", h1))
hdr = ["Problema", "Ingenua", "Memoización", "Tabulación", "Tab. reducida"]
filas = [hdr,
         ["Mochila 0/1", "O(2^n) tiempo\nO(n) pila", "O(n·W) tiempo\nO(n·W) + O(n) pila",
          "O(n·W) tiempo\nO(n·W) memoria", "O(n·W) tiempo\nO(W) memoria"],
         ["Cambio", "exponencial en el monto\nO(a) pila", "O(a·k) tiempo\nO(a) + O(a) pila",
          "O(a·k) tiempo\nO(a) memoria", "—"],
         ["LCSq", "O(2^(m+n)) peor caso\nO(m+n) pila", "O(m·n) tiempo\nO(m·n) + O(m+n) pila",
          "O(m·n) tiempo\nO(m·n) memoria", "O(m·n) tiempo\nO(n) memoria"],
         ["LCS", "exponencial (tres ramas)\nO(m+n) pila", "O(m·n) tiempo\nO(m·n) + pila", "O(m·n) tiempo\nO(m·n) memoria",
          "O(m·n) tiempo\nO(n) memoria"]]
t = tabla(filas, [0.85 * inch, 1.45 * inch, 1.6 * inch, 1.45 * inch, 1.3 * inch])
t.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "LEFT"), ("FONTSIZE", (0, 0), (-1, -1), 7.6)]))
P.append(bloque("Tabla 8. Complejidades. n y W en la mochila; a es el monto y k el número de monedas; m y n las "
                "longitudes de las cadenas.", t))
P.append(Paragraph(
    "En los cuatro problemas el patrón es el mismo: la recursión ingenua resuelve repetidamente los mismos "
    "subproblemas y su costo explota (a partir de unas decenas de elementos tarda segundos o minutos), mientras "
    "que memoización y tabulación lo reducen a una cantidad polinomial al resolver cada subproblema una sola "
    "vez. Entre las dos, la tabulación fue más rápida en todos los tamaños grandes (de 2 a 14 veces) y no tiene "
    "el límite de profundidad de pila de la memoización, que en el cambio con montos grandes domina el consumo de "
    "memoria. La memoización conserva la ventaja de que resuelve solo los subproblemas alcanzables y se escribe "
    "casi igual que la recurrencia, lo que la hace la forma más directa de pasar de la definición a un programa "
    "correcto (en la mochila con W = 1000 llega a una décima de milisegundo). Cuando solo se necesita el valor "
    "óptimo, conservar únicamente los renglones necesarios reduce la memoria de O(n·W) o O(m·n) a O(W) u O(n) y "
    "además acelera la ejecución, pero se pierde la posibilidad de reconstruir la solución.", body))

# ============================================================ repositorio
P.append(Paragraph("Repositorio y reproducción", h1))
P.append(Paragraph(
    "El repositorio contiene los tres programas en src/ (knapsack.c, coin_change.c, lcs.c), las utilidades comunes "
    "en include/common.h, los scripts de experimentos y de reporte en scripts/, los resultados crudos en results/ y "
    "este PDF en report/. Se compila con <i>make</i>, se prueba con <i>make test</i>, los experimentos se repiten "
    "con <i>make bench</i> y este reporte se regenera con <i>make report</i>. El README describe el uso de cada "
    "programa.", body))

doc = SimpleDocTemplate(os.path.join(REP, "Reporte_Programacion_Dinamica.pdf"), pagesize=letter,
                        leftMargin=0.8 * inch, rightMargin=0.8 * inch, topMargin=0.75 * inch,
                        bottomMargin=0.75 * inch, title="Programación dinámica: mochila, cambio, LCSq y LCS",
                        author="Carlos")
doc.build(P)
print("PDF listo")

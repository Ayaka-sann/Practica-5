# Programación dinámica en C

Cuatro problemas clásicos, cada uno en tres versiones (recursividad ingenua, memoización y
tabulación), con pruebas automáticas, experimentos de tiempo y memoria, y un reporte en PDF.

| Problema | Archivo | Versiones |
|---|---|---|
| Mochila 0/1 | `src/knapsack.c` | `naive`, `memo`, `tab`, `tab1d` (un solo renglón) |
| Cambio (mínimo de monedas) | `src/coin_change.c` | `naive`, `memo`, `tab` |
| Subsecuencia común más larga (LCSq) | `src/lcs.c` (`lcsq`) | `naive`, `memo`, `tab`, `tab2row` (dos renglones) |
| Subcadena común más larga (LCS) | `src/lcs.c` (`lcs`) | `naive`, `memo`, `tab`, `tab2row` (dos renglones) |

Las tabulaciones completas (`tab`) también reconstruyen la solución (objetos elegidos, monedas usadas,
subsecuencia o subcadena); las pruebas verifican que esa reconstrucción sea válida.

## Requisitos

`gcc` (C11, con pthreads) y `make`. Para los experimentos y el reporte: `python3` con `matplotlib` y `reportlab`.

## Uso

```sh
make            # compila en bin/
make test       # casos conocidos + comparación cruzada de las versiones en 300 instancias aleatorias
make bench      # corre todos los experimentos (varios minutos) y escribe results/*.csv
make report     # genera report/Reporte_Programacion_Dinamica.pdf a partir de results/*.csv
```

Ejecución individual (salida en una línea CSV: problema, versión, tamaños, repeticiones, mediana en ms,
resultado, llamadas recursivas, bytes de pila, pico de bytes pedidos con malloc, VmHWM en kB):

```sh
./bin/knapsack    <naive|memo|tab|tab1d> <n> <W> <repeticiones> <semilla>
./bin/coin_change <naive|memo|tab> <monto> <m1,m2,...> <repeticiones>
./bin/lcs         <lcsq|lcs> <naive|memo|tab|tab2row> <m> <n> <repeticiones> <semilla>
```

## Notas de implementación

- **Medición.** El tiempo usa `clock_gettime(CLOCK_MONOTONIC)` y se reporta la mediana de las repeticiones.
  La memoria se reporta como bytes pedidos con `malloc` (contabilizados por el programa), bytes de pila usados
  por la recursión (sonda con `__builtin_frame_address`) y `VmHWM` de `/proc/self/status`.
- **Pila.** Las versiones recursivas corren en un hilo con 1 GiB de pila, porque la memoización del cambio
  recurre hasta una profundidad igual al monto.
- **LCS (subcadena).** La versión ingenua usa la recursión de tres ramas con contador de racha `g(i,j,c)`.
  La memoización no guarda `(i,j,c)` (costaría O(m·n·min(m,n)) de memoria); memoiza el sufijo común que termina
  en `(i,j)` y toma el máximo de todos.
- **Cambio.** Resultado `-1` si el monto no se puede formar.
- **Datos.** Mochila: pesos y valores en [1,100]. LCS/LCSq: cadenas aleatorias sobre {A,C,G,T}. Semillas fijas.

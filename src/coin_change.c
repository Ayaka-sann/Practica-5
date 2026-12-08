/*
 * coin_change.c — Problema del cambio: mínimo número de monedas que suman un monto.
 *
 * Versiones:
 *   naive  recursión ingenua: f(a) = 1 + min_j f(a - c_j)                     exponencial
 *   memo   la misma recursión con un arreglo f[0..a] de resultados             O(a·k) tiempo, O(a) espacio + pila
 *   tab    tabulación ascendente f[0..a] (permite reconstruir las monedas)     O(a·k) tiempo, O(a) espacio
 * El resultado es -1 si el monto no se puede formar.
 *
 * Uso:   ./coin_change <naive|memo|tab> <monto> <m1,m2,...> <repeticiones>
 *        ./coin_change test
 * Salida (CSV): problema,version,monto,k,reps,mediana_ms,resultado,llamadas,pila_bytes,heap_pico_bytes,vmhwm_kb
 */
#include "common.h"

#define INF (1 << 29)

typedef struct { const int *c; int k; } Monedas;

/* ---------- 1. recursión ingenua ---------- */
static int cc_naive(const Monedas *m, int a) {
    PROBE();
    if (a == 0) return 0;
    int mejor = INF;
    for (int j = 0; j < m->k; j++)
        if (m->c[j] <= a) {
            int r = cc_naive(m, a - m->c[j]);
            if (r + 1 < mejor) mejor = r + 1;
        }
    return mejor;
}

/* ---------- 2. memoización ---------- */
static int cc_memo_rec(const Monedas *m, int *memo, int a) {
    PROBE();
    if (a == 0) return 0;
    if (memo[a] >= 0) return memo[a];
    int mejor = INF;
    for (int j = 0; j < m->k; j++)
        if (m->c[j] <= a) {
            int r = cc_memo_rec(m, memo, a - m->c[j]);
            if (r + 1 < mejor) mejor = r + 1;
        }
    return memo[a] = mejor;
}
static int cc_memo(const Monedas *m, int a) {
    size_t bytes = ((size_t)a + 1) * sizeof(int);
    int *memo = xalloc(bytes);
    memset(memo, 0xFF, bytes);                       /* -1 = sin calcular */
    int r = cc_memo_rec(m, memo, a);
    xfree(memo, bytes);
    return r;
}

/* ---------- 3. tabulación; si lista != NULL guarda las monedas usadas ---------- */
static int cc_tab(const Monedas *m, int a, int *lista) {
    size_t bytes = ((size_t)a + 1) * sizeof(int);
    int *f = xalloc(bytes);
    int *ultima = lista ? xalloc(bytes) : NULL;
    f[0] = 0;
    for (int x = 1; x <= a; x++) {
        int mejor = INF, cual = -1;
        for (int j = 0; j < m->k; j++)
            if (m->c[j] <= x && f[x - m->c[j]] + 1 < mejor) { mejor = f[x - m->c[j]] + 1; cual = m->c[j]; }
        f[x] = mejor;
        if (ultima) ultima[x] = cual;
    }
    int r = f[a];
    if (lista && r < INF)
        for (int x = a, i = 0; x > 0; x -= ultima[x]) lista[i++] = ultima[x];
    xfree(f, bytes);
    if (ultima) xfree(ultima, bytes);
    return r;
}

static int resolver(const char *ver, const Monedas *m, int a) {
    int r;
    if (!strcmp(ver, "naive")) r = cc_naive(m, a);
    else if (!strcmp(ver, "memo")) r = cc_memo(m, a);
    else if (!strcmp(ver, "tab")) r = cc_tab(m, a, NULL);
    else { fprintf(stderr, "versión desconocida: %s\n", ver); exit(1); }
    return r >= INF ? -1 : r;
}

/* ---------- ejecución medida ---------- */
struct job { const char *ver; const Monedas *m; int monto, reps, res; double med; unsigned long long calls; size_t pila; };

static void job_run(void *arg) {
    struct job *j = (struct job *)arg;
    double *t = malloc(sizeof(double) * (size_t)j->reps);
    for (int r = 0; r < j->reps; r++) {
        probe_reset();
        double t0 = now_ms();
        j->res = resolver(j->ver, j->m, j->monto);
        t[r] = now_ms() - t0;
    }
    j->calls = n_calls;
    j->pila = probe_stack_bytes();
    j->med = mediana(t, j->reps);
    free(t);
}

/* ---------- pruebas ---------- */
static int fallos = 0;
#define CHECK(cond, ...) do { if (!(cond)) { fallos++; printf("FALLO: "); printf(__VA_ARGS__); printf("\n"); } } while (0)

static void caso(const int *c, int k, int a, int esperado) {
    Monedas m = {c, k};
    const char *vers[] = {"naive", "memo", "tab"};
    for (int v = 0; v < 3; v++)
        CHECK(resolver(vers[v], &m, a) == esperado, "monto %d (%s): esperado %d", a, vers[v], esperado);
}

static int test_main(void) {
    int c1[] = {1, 2, 5}, c2[] = {2}, c3[] = {1, 3, 4}, c4[] = {1, 5, 10, 25};
    caso(c1, 3, 11, 3);
    caso(c2, 1, 3, -1);        /* imposible */
    caso(c3, 3, 6, 2);         /* el voraz daría 3 monedas (4+1+1); lo óptimo es 3+3 */
    caso(c4, 4, 63, 6);
    caso(c1, 3, 0, 0);

    int casos = 0;
    for (int s = 0; s < 300; s++) {
        rng_seed((uint64_t)s + 1);
        int k = 1 + (int)(rng() % 4), c[4];
        for (int j = 0; j < k; j++) c[j] = 1 + (int)(rng() % 12);
        int a = (int)(rng() % 22);
        Monedas m = {c, k};
        int ref = resolver("naive", &m, a);
        CHECK(resolver("memo", &m, a) == ref, "memo != naive (s=%d)", s);
        CHECK(resolver("tab", &m, a) == ref, "tab != naive (s=%d)", s);
        if (ref >= 0) {                                /* la reconstrucción debe sumar el monto con 'ref' monedas */
            int lista[64], suma = 0;
            CHECK(cc_tab(&m, a, lista) == ref, "reconstrucción: conteo (s=%d)", s);
            for (int i = 0; i < ref; i++) suma += lista[i];
            CHECK(suma == a, "reconstrucción: suma %d != %d (s=%d)", suma, a, s);
        }
        casos++;
    }
    printf("coin_change: %s (%d instancias aleatorias + 5 casos conocidos)\n", fallos ? "CON FALLOS" : "OK", casos);
    return fallos ? 1 : 0;
}

int main(int argc, char **argv) {
    if (argc == 2 && !strcmp(argv[1], "test")) return test_main();
    if (argc != 5) {
        fprintf(stderr, "uso: %s <naive|memo|tab> <monto> <m1,m2,...> <repeticiones>\n       %s test\n", argv[0], argv[0]);
        return 1;
    }
    int monto = atoi(argv[2]), reps = atoi(argv[4]), k = 0, c[64];
    for (char *tok = strtok(argv[3], ","); tok && k < 64; tok = strtok(NULL, ",")) c[k++] = atoi(tok);
    Monedas m = {c, k};
    struct job j = {argv[1], &m, monto, reps, 0, 0, 0, 0};
    run_big_stack(job_run, &j);
    printf("coin_change,%s,%d,%d,%d,%.6f,%d,%llu,%zu,%zu,%ld\n", argv[1], monto, k, reps, j.med, j.res,
           j.calls, j.pila, mem_peak, vmhwm_kb());
    return 0;
}

/*
 * knapsack.c — Problema de la mochila 0/1 (maximizar el valor con capacidad W).
 *
 * Versiones:
 *   naive  recursión ingenua: f(i,c) = max(f(i-1,c), v_i + f(i-1,c-w_i))      O(2^n)
 *   memo   la misma recursión con una tabla (n+1)x(W+1) de resultados          O(n·W) tiempo y espacio
 *   tab    tabulación ascendente con tabla (n+1)x(W+1) (permite reconstruir)   O(n·W) tiempo y espacio
 *   tab1d  tabulación con un solo renglón de W+1 valores (solo el valor)       O(n·W) tiempo, O(W) espacio
 *
 * Uso:   ./knapsack <naive|memo|tab|tab1d> <n> <W> <repeticiones> <semilla>
 *        ./knapsack test
 * Salida (CSV): problema,version,n,W,reps,mediana_ms,resultado,llamadas,pila_bytes,heap_pico_bytes,vmhwm_kb
 */
#include "common.h"

typedef struct { int n, W; int *w, *v; } KP;

static KP kp_generar(int n, int W, uint64_t semilla) {
    KP p = {n, W, malloc(sizeof(int) * (size_t)(n ? n : 1)), malloc(sizeof(int) * (size_t)(n ? n : 1))};
    rng_seed(semilla);
    for (int i = 0; i < n; i++) {
        p.w[i] = 1 + (int)(rng() % 100);   /* pesos en [1,100]  */
        p.v[i] = 1 + (int)(rng() % 100);   /* valores en [1,100] */
    }
    return p;
}
static void kp_liberar(KP *p) { free(p->w); free(p->v); }

/* ---------- 1. recursión ingenua ---------- */
static long long ks_naive(const KP *p, int i, int cap) {
    PROBE();
    if (i == 0 || cap == 0) return 0;
    long long sin = ks_naive(p, i - 1, cap);
    if (p->w[i - 1] > cap) return sin;
    long long con = p->v[i - 1] + ks_naive(p, i - 1, cap - p->w[i - 1]);
    return con > sin ? con : sin;
}

/* ---------- 2. memoización ---------- */
static int ks_memo_rec(const KP *p, int *memo, int i, int cap) {
    PROBE();
    if (i == 0 || cap == 0) return 0;
    int *m = &memo[(size_t)i * (p->W + 1) + cap];
    if (*m >= 0) return *m;
    int sin = ks_memo_rec(p, memo, i - 1, cap);
    int mejor = sin;
    if (p->w[i - 1] <= cap) {
        int con = p->v[i - 1] + ks_memo_rec(p, memo, i - 1, cap - p->w[i - 1]);
        if (con > mejor) mejor = con;
    }
    return *m = mejor;
}
static long long ks_memo(const KP *p) {
    size_t celdas = (size_t)(p->n + 1) * (p->W + 1);
    int *memo = xalloc(celdas * sizeof(int));
    memset(memo, 0xFF, celdas * sizeof(int));          /* -1 = sin calcular */
    long long r = ks_memo_rec(p, memo, p->n, p->W);
    xfree(memo, celdas * sizeof(int));
    return r;
}

/* ---------- 3. tabulación (tabla completa); opcionalmente reconstruye los objetos ---------- */
static long long ks_tab(const KP *p, int *elegidos /* arreglo de n o NULL */) {
    int W1 = p->W + 1;
    size_t celdas = (size_t)(p->n + 1) * W1;
    int *dp = xalloc(celdas * sizeof(int));
    for (int c = 0; c <= p->W; c++) dp[c] = 0;
    for (int i = 1; i <= p->n; i++)
        for (int c = 0; c <= p->W; c++) {
            int v = dp[(size_t)(i - 1) * W1 + c];
            if (p->w[i - 1] <= c) {
                int con = p->v[i - 1] + dp[(size_t)(i - 1) * W1 + c - p->w[i - 1]];
                if (con > v) v = con;
            }
            dp[(size_t)i * W1 + c] = v;
        }
    long long r = dp[(size_t)p->n * W1 + p->W];
    if (elegidos) {
        int c = p->W;
        for (int i = p->n; i >= 1; i--) {
            if (dp[(size_t)i * W1 + c] != dp[(size_t)(i - 1) * W1 + c]) { elegidos[i - 1] = 1; c -= p->w[i - 1]; }
            else elegidos[i - 1] = 0;
        }
    }
    xfree(dp, celdas * sizeof(int));
    return r;
}

/* ---------- 4. tabulación con un solo renglón ---------- */
static long long ks_tab1d(const KP *p) {
    int *fila = xalloc((size_t)(p->W + 1) * sizeof(int));
    memset(fila, 0, (size_t)(p->W + 1) * sizeof(int));
    for (int i = 0; i < p->n; i++)
        for (int c = p->W; c >= p->w[i]; c--) {
            int con = p->v[i] + fila[c - p->w[i]];
            if (con > fila[c]) fila[c] = con;
        }
    long long r = fila[p->W];
    xfree(fila, (size_t)(p->W + 1) * sizeof(int));
    return r;
}

static long long resolver(const char *ver, const KP *p) {
    if (!strcmp(ver, "naive")) return ks_naive(p, p->n, p->W);
    if (!strcmp(ver, "memo"))  return ks_memo(p);
    if (!strcmp(ver, "tab"))   return ks_tab(p, NULL);
    if (!strcmp(ver, "tab1d")) return ks_tab1d(p);
    fprintf(stderr, "versión desconocida: %s\n", ver);
    exit(1);
}

/* ---------- ejecución medida (en un hilo con pila grande) ---------- */
struct job { const char *ver; KP *p; int reps; double med; long long res; unsigned long long calls; size_t pila; };

static void job_run(void *arg) {
    struct job *j = (struct job *)arg;
    double *t = malloc(sizeof(double) * (size_t)j->reps);
    for (int r = 0; r < j->reps; r++) {
        probe_reset();
        double t0 = now_ms();
        j->res = resolver(j->ver, j->p);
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

static int test_main(void) {
    /* casos conocidos */
    int w1[] = {1, 3, 4, 5}, v1[] = {1, 4, 5, 7};
    KP a = {4, 7, w1, v1};
    const char *vers[] = {"naive", "memo", "tab", "tab1d"};
    for (int k = 0; k < 4; k++) CHECK(resolver(vers[k], &a) == 9, "caso 1 (%s)", vers[k]);
    int w2[] = {10, 20, 30}, v2[] = {60, 100, 120};
    KP b = {3, 50, w2, v2};
    for (int k = 0; k < 4; k++) CHECK(resolver(vers[k], &b) == 220, "caso 2 (%s)", vers[k]);
    KP c0 = {3, 0, w2, v2};                              /* capacidad 0 */
    for (int k = 0; k < 4; k++) CHECK(resolver(vers[k], &c0) == 0, "capacidad 0 (%s)", vers[k]);

    /* comparación cruzada en instancias aleatorias, y validación de la reconstrucción */
    int casos = 0;
    for (int s = 0; s < 300; s++) {
        int n = 1 + s % 15, W = (s * 7) % 120;
        KP p = kp_generar(n, W, (uint64_t)s + 1);
        long long ref = ks_naive(&p, p.n, p.W);
        CHECK(ks_memo(&p) == ref, "memo != naive (s=%d)", s);
        CHECK(ks_tab1d(&p) == ref, "tab1d != naive (s=%d)", s);
        int el[16];
        CHECK(ks_tab(&p, el) == ref, "tab != naive (s=%d)", s);
        long long pes = 0, val = 0;
        for (int i = 0; i < n; i++) if (el[i]) { pes += p.w[i]; val += p.v[i]; }
        CHECK(pes <= W && val == ref, "reconstrucción inválida (s=%d)", s);
        kp_liberar(&p);
        casos++;
    }
    printf("knapsack: %s (%d instancias aleatorias + 3 casos conocidos)\n", fallos ? "CON FALLOS" : "OK", casos);
    return fallos ? 1 : 0;
}

int main(int argc, char **argv) {
    if (argc == 2 && !strcmp(argv[1], "test")) return test_main();
    if (argc != 6) {
        fprintf(stderr, "uso: %s <naive|memo|tab|tab1d> <n> <W> <repeticiones> <semilla>\n       %s test\n", argv[0], argv[0]);
        return 1;
    }
    int n = atoi(argv[2]), W = atoi(argv[3]), reps = atoi(argv[4]);
    KP p = kp_generar(n, W, strtoull(argv[5], NULL, 10));
    struct job j = {argv[1], &p, reps, 0, 0, 0, 0};
    run_big_stack(job_run, &j);
    printf("knapsack,%s,%d,%d,%d,%.6f,%lld,%llu,%zu,%zu,%ld\n", argv[1], n, W, reps, j.med, j.res,
           j.calls, j.pila, mem_peak, vmhwm_kb());
    kp_liberar(&p);
    return 0;
}

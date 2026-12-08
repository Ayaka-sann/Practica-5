/*
 * lcs.c — Subsecuencia común más larga (LCSq) y subcadena común más larga (LCS).
 *
 *  LCSq (los caracteres no tienen que ser contiguos):
 *    naive    f(i,j) = 1+f(i-1,j-1) si a[i]=b[j]; si no, max(f(i-1,j), f(i,j-1))     exponencial
 *    memo     la misma recursión con tabla (m+1)x(n+1)                                O(m·n) tiempo y espacio
 *    tab      tabulación con tabla completa (reconstruye la subsecuencia)              O(m·n) tiempo y espacio
 *    tab2row  tabulación con dos renglones (solo la longitud)                          O(m·n) tiempo, O(n) espacio
 *
 *  LCS = subcadena común (caracteres contiguos):
 *    naive    recursión de tres ramas con contador de racha: g(i,j,c)                  exponencial
 *    memo     recursión sobre g(i,j) = longitud del sufijo común que termina en (i,j),
 *             memoizada, y respuesta = max sobre todos (i,j)                           O(m·n)
 *    tab      tabulación con tabla completa (reconstruye la subcadena)                 O(m·n) tiempo y espacio
 *    tab2row  tabulación con dos renglones (solo la longitud)                          O(m·n) tiempo, O(n) espacio
 *
 * Uso:   ./lcs <lcsq|lcs> <naive|memo|tab|tab2row> <m> <n> <repeticiones> <semilla>
 *        ./lcs test
 * Las cadenas son aleatorias sobre el alfabeto {A,C,G,T}.
 * Salida (CSV): problema,version,m,n,reps,mediana_ms,resultado,llamadas,pila_bytes,heap_pico_bytes,vmhwm_kb
 */
#include "common.h"

typedef struct { const char *a, *b; int m, n; } Par;

static char *cadena_aleatoria(int len) {
    static const char alfabeto[] = "ACGT";
    char *s = malloc((size_t)len + 1);
    for (int i = 0; i < len; i++) s[i] = alfabeto[rng() % 4];
    s[len] = '\0';
    return s;
}

static inline int max2(int x, int y) { return x > y ? x : y; }

/* ======================= LCSq: subsecuencia ======================= */
static int sq_naive(const Par *p, int i, int j) {
    PROBE();
    if (i == 0 || j == 0) return 0;
    if (p->a[i - 1] == p->b[j - 1]) return 1 + sq_naive(p, i - 1, j - 1);
    return max2(sq_naive(p, i - 1, j), sq_naive(p, i, j - 1));
}

static int sq_memo_rec(const Par *p, int *memo, int i, int j) {
    PROBE();
    if (i == 0 || j == 0) return 0;
    int *c = &memo[(size_t)i * (p->n + 1) + j];
    if (*c >= 0) return *c;
    if (p->a[i - 1] == p->b[j - 1]) return *c = 1 + sq_memo_rec(p, memo, i - 1, j - 1);
    return *c = max2(sq_memo_rec(p, memo, i - 1, j), sq_memo_rec(p, memo, i, j - 1));
}
static int sq_memo(const Par *p) {
    size_t bytes = (size_t)(p->m + 1) * (p->n + 1) * sizeof(int);
    int *memo = xalloc(bytes);
    memset(memo, 0xFF, bytes);
    int r = sq_memo_rec(p, memo, p->m, p->n);
    xfree(memo, bytes);
    return r;
}

/* out: NULL o un buffer de al menos min(m,n)+1 caracteres */
static int sq_tab(const Par *p, char *out) {
    int n1 = p->n + 1;
    size_t bytes = (size_t)(p->m + 1) * n1 * sizeof(int);
    int *dp = xalloc(bytes);
    for (int j = 0; j <= p->n; j++) dp[j] = 0;
    for (int i = 1; i <= p->m; i++) {
        dp[(size_t)i * n1] = 0;
        for (int j = 1; j <= p->n; j++)
            dp[(size_t)i * n1 + j] = (p->a[i - 1] == p->b[j - 1])
                ? dp[(size_t)(i - 1) * n1 + j - 1] + 1
                : max2(dp[(size_t)(i - 1) * n1 + j], dp[(size_t)i * n1 + j - 1]);
    }
    int r = dp[(size_t)p->m * n1 + p->n];
    if (out) {
        int i = p->m, j = p->n, k = r;
        out[k] = '\0';
        while (i > 0 && j > 0) {
            if (p->a[i - 1] == p->b[j - 1]) { out[--k] = p->a[i - 1]; i--; j--; }
            else if (dp[(size_t)(i - 1) * n1 + j] >= dp[(size_t)i * n1 + j - 1]) i--;
            else j--;
        }
    }
    xfree(dp, bytes);
    return r;
}

static int sq_tab2row(const Par *p) {
    size_t bytes = (size_t)(p->n + 1) * sizeof(int);
    int *prev = xalloc(bytes), *cur = xalloc(bytes);
    memset(prev, 0, bytes);
    memset(cur, 0, bytes);
    for (int i = 1; i <= p->m; i++) {
        cur[0] = 0;
        for (int j = 1; j <= p->n; j++)
            cur[j] = (p->a[i - 1] == p->b[j - 1]) ? prev[j - 1] + 1 : max2(prev[j], cur[j - 1]);
        int *t = prev; prev = cur; cur = t;
    }
    int r = prev[p->n];
    xfree(prev, bytes);
    xfree(cur, bytes);
    return r;
}

/* ======================= LCS: subcadena ======================= */
/* g(i,j,c): c = longitud de la racha de coincidencias que viene "de arriba" */
static int sub_naive(const Par *p, int i, int j, int c) {
    PROBE();
    if (i == 0 || j == 0) return c;
    int res = c;
    if (p->a[i - 1] == p->b[j - 1]) res = sub_naive(p, i - 1, j - 1, c + 1);
    res = max2(res, sub_naive(p, i - 1, j, 0));
    res = max2(res, sub_naive(p, i, j - 1, 0));
    return res;
}

/* sufijo común más largo que termina en a[i-1], b[j-1] */
static int sub_suf(const Par *p, int *memo, int i, int j) {
    PROBE();
    if (i == 0 || j == 0) return 0;
    int *c = &memo[(size_t)i * (p->n + 1) + j];
    if (*c >= 0) return *c;
    return *c = (p->a[i - 1] == p->b[j - 1]) ? 1 + sub_suf(p, memo, i - 1, j - 1) : 0;
}
static int sub_memo(const Par *p) {
    size_t bytes = (size_t)(p->m + 1) * (p->n + 1) * sizeof(int);
    int *memo = xalloc(bytes);
    memset(memo, 0xFF, bytes);
    int mejor = 0;
    for (int i = 1; i <= p->m; i++)
        for (int j = 1; j <= p->n; j++) mejor = max2(mejor, sub_suf(p, memo, i, j));
    xfree(memo, bytes);
    return mejor;
}

/* out: NULL o buffer de al menos min(m,n)+1 caracteres */
static int sub_tab(const Par *p, char *out) {
    int n1 = p->n + 1;
    size_t bytes = (size_t)(p->m + 1) * n1 * sizeof(int);
    int *dp = xalloc(bytes);
    for (int j = 0; j <= p->n; j++) dp[j] = 0;
    int mejor = 0, fin = 0;
    for (int i = 1; i <= p->m; i++) {
        dp[(size_t)i * n1] = 0;
        for (int j = 1; j <= p->n; j++) {
            int v = (p->a[i - 1] == p->b[j - 1]) ? dp[(size_t)(i - 1) * n1 + j - 1] + 1 : 0;
            dp[(size_t)i * n1 + j] = v;
            if (v > mejor) { mejor = v; fin = i; }
        }
    }
    if (out) { memcpy(out, p->a + fin - mejor, (size_t)mejor); out[mejor] = '\0'; }
    xfree(dp, bytes);
    return mejor;
}

static int sub_tab2row(const Par *p) {
    size_t bytes = (size_t)(p->n + 1) * sizeof(int);
    int *prev = xalloc(bytes), *cur = xalloc(bytes);
    memset(prev, 0, bytes);
    memset(cur, 0, bytes);
    int mejor = 0;
    for (int i = 1; i <= p->m; i++) {
        cur[0] = 0;
        for (int j = 1; j <= p->n; j++) {
            cur[j] = (p->a[i - 1] == p->b[j - 1]) ? prev[j - 1] + 1 : 0;
            if (cur[j] > mejor) mejor = cur[j];
        }
        int *t = prev; prev = cur; cur = t;
    }
    xfree(prev, bytes);
    xfree(cur, bytes);
    return mejor;
}

static int resolver(const char *prob, const char *ver, const Par *p) {
    int sq = !strcmp(prob, "lcsq");
    if (!strcmp(ver, "naive"))   return sq ? sq_naive(p, p->m, p->n) : sub_naive(p, p->m, p->n, 0);
    if (!strcmp(ver, "memo"))    return sq ? sq_memo(p) : sub_memo(p);
    if (!strcmp(ver, "tab"))     return sq ? sq_tab(p, NULL) : sub_tab(p, NULL);
    if (!strcmp(ver, "tab2row")) return sq ? sq_tab2row(p) : sub_tab2row(p);
    fprintf(stderr, "versión desconocida: %s\n", ver);
    exit(1);
}

/* ---------- ejecución medida ---------- */
struct job { const char *prob, *ver; const Par *p; int reps, res; double med; unsigned long long calls; size_t pila; };

static void job_run(void *arg) {
    struct job *j = (struct job *)arg;
    double *t = malloc(sizeof(double) * (size_t)j->reps);
    for (int r = 0; r < j->reps; r++) {
        probe_reset();
        double t0 = now_ms();
        j->res = resolver(j->prob, j->ver, j->p);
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

static int es_subsecuencia(const char *s, const char *t) {
    for (; *t && *s; t++) if (*s == *t) s++;
    return *s == '\0';
}

static void caso(const char *a, const char *b, int esp_sq, int esp_sub) {
    Par p = {a, b, (int)strlen(a), (int)strlen(b)};
    const char *vers[] = {"naive", "memo", "tab", "tab2row"};
    for (int v = 0; v < 4; v++) {
        CHECK(resolver("lcsq", vers[v], &p) == esp_sq, "LCSq(%s,%s) %s", a, b, vers[v]);
        CHECK(resolver("lcs", vers[v], &p) == esp_sub, "LCS(%s,%s) %s", a, b, vers[v]);
    }
}

static int test_main(void) {
    caso("ABCBDAB", "BDCABA", 4, 2);
    caso("AGGTAB", "GXTXAYB", 4, 1);
    caso("GeeksforGeeks", "GeeksQuiz", 5, 5);
    caso("abcdxyz", "xyzabcd", 4, 4);
    caso("zxabcdezy", "yzabcdezx", 7, 6);
    caso("", "ABC", 0, 0);
    caso("ABC", "", 0, 0);
    caso("AAAA", "AAAA", 4, 4);

    int casos = 0;
    for (int s = 0; s < 300; s++) {
        rng_seed((uint64_t)s + 1);
        int m = (int)(rng() % 10), n = (int)(rng() % 10);
        char *a = cadena_aleatoria(m), *b = cadena_aleatoria(n);
        Par p = {a, b, m, n};
        int r_sq = sq_naive(&p, m, n), r_sub = sub_naive(&p, m, n, 0);
        CHECK(sq_memo(&p) == r_sq && sq_tab(&p, NULL) == r_sq && sq_tab2row(&p) == r_sq, "LCSq difiere (s=%d)", s);
        CHECK(sub_memo(&p) == r_sub && sub_tab(&p, NULL) == r_sub && sub_tab2row(&p) == r_sub, "LCS difiere (s=%d)", s);
        char buf[32];
        sq_tab(&p, buf);
        CHECK((int)strlen(buf) == r_sq && es_subsecuencia(buf, a) && es_subsecuencia(buf, b),
              "subsecuencia reconstruida inválida (s=%d)", s);
        sub_tab(&p, buf);
        CHECK((int)strlen(buf) == r_sub && (r_sub == 0 || (strstr(a, buf) && strstr(b, buf))),
              "subcadena reconstruida inválida (s=%d)", s);
        free(a); free(b);
        casos++;
    }
    printf("lcs: %s (%d instancias aleatorias + 8 casos conocidos)\n", fallos ? "CON FALLOS" : "OK", casos);
    return fallos ? 1 : 0;
}

int main(int argc, char **argv) {
    if (argc == 2 && !strcmp(argv[1], "test")) return test_main();
    if (argc != 7 || (strcmp(argv[1], "lcsq") && strcmp(argv[1], "lcs"))) {
        fprintf(stderr, "uso: %s <lcsq|lcs> <naive|memo|tab|tab2row> <m> <n> <repeticiones> <semilla>\n       %s test\n",
                argv[0], argv[0]);
        return 1;
    }
    int m = atoi(argv[3]), n = atoi(argv[4]), reps = atoi(argv[5]);
    rng_seed(strtoull(argv[6], NULL, 10));
    char *a = cadena_aleatoria(m), *b = cadena_aleatoria(n);
    Par p = {a, b, m, n};
    struct job j = {argv[1], argv[2], &p, reps, 0, 0, 0, 0};
    run_big_stack(job_run, &j);
    printf("%s,%s,%d,%d,%d,%.6f,%d,%llu,%zu,%zu,%ld\n", argv[1], argv[2], m, n, reps, j.med, j.res,
           j.calls, j.pila, mem_peak, vmhwm_kb());
    free(a); free(b);
    return 0;
}

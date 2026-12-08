/*
 * common.h — utilidades compartidas por los programas de programación dinámica:
 *   - reloj, generador pseudoaleatorio reproducible
 *   - contabilidad de memoria (bytes pedidos con malloc) y lectura de VmHWM
 *   - sonda de pila (bytes de pila usados por la recursión) y contador de llamadas
 *   - ejecución en un hilo con pila grande (las versiones recursivas pueden ser muy profundas)
 */
#ifndef COMMON_H
#define COMMON_H

#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <time.h>
#include <pthread.h>

/* ---------- memoria ---------- */
static size_t mem_cur = 0, mem_peak = 0;

static void *xalloc(size_t n) {
    void *p = malloc(n ? n : 1);
    if (!p) { fprintf(stderr, "SIN MEMORIA al pedir %zu bytes\n", n); exit(2); }
    mem_cur += n;
    if (mem_cur > mem_peak) mem_peak = mem_cur;
    return p;
}
static void xfree(void *p, size_t n) { free(p); mem_cur -= n; }

static long vmhwm_kb(void) {
    FILE *f = fopen("/proc/self/status", "r");
    char line[256];
    long v = -1;
    if (!f) return -1;
    while (fgets(line, sizeof line, f))
        if (sscanf(line, "VmHWM: %ld kB", &v) == 1) break;
    fclose(f);
    return v;
}

/* ---------- tiempo ---------- */
static double now_ms(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return ts.tv_sec * 1e3 + ts.tv_nsec / 1e6;
}

static int cmp_double(const void *a, const void *b) {
    double x = *(const double *)a, y = *(const double *)b;
    return (x > y) - (x < y);
}
static double mediana(double *v, int n) {
    qsort(v, (size_t)n, sizeof(double), cmp_double);
    return (n % 2) ? v[n / 2] : 0.5 * (v[n / 2 - 1] + v[n / 2]);
}

/* ---------- generador xorshift64* ---------- */
static uint64_t rng_state = 88172645463325252ULL;
static void rng_seed(uint64_t s) {
    rng_state = 88172645463325252ULL ^ (s * 0x9E3779B97F4A7C15ULL);
    for (int i = 0; i < 16; i++) { rng_state ^= rng_state >> 12; rng_state ^= rng_state << 25; rng_state ^= rng_state >> 27; }
}
static inline uint64_t rng(void) {
    uint64_t x = rng_state;
    x ^= x >> 12; x ^= x << 25; x ^= x >> 27;
    rng_state = x;
    return x * 2685821657736338717ULL;
}

/* ---------- contador de llamadas y sonda de pila ---------- */
static unsigned long long n_calls = 0;
static char *stack_high = NULL, *stack_low = NULL;

/* Se coloca al inicio de cada función recursiva: cuenta la llamada y registra la
   dirección más baja alcanzada por la pila (la pila crece hacia direcciones menores). */
#define PROBE()                                                    \
    do {                                                           \
        char *_fp = (char *)__builtin_frame_address(0);            \
        n_calls++;                                                 \
        if (_fp < stack_low) stack_low = _fp;                      \
    } while (0)

static void probe_reset(void) {
    n_calls = 0;
    stack_high = stack_low = (char *)__builtin_frame_address(0);
}
static size_t probe_stack_bytes(void) { return (size_t)(stack_high - stack_low); }

/* ---------- hilo con pila grande ---------- */
typedef void (*task_fn)(void *);
struct task_ctx { task_fn fn; void *arg; };

static void *task_main(void *p) {
    struct task_ctx *c = (struct task_ctx *)p;
    c->fn(c->arg);
    return NULL;
}

/* Ejecuta fn(arg) en un hilo con 1 GiB de pila (memoria virtual; solo se usa lo que se toca). */
static void run_big_stack(task_fn fn, void *arg) {
    pthread_attr_t at;
    pthread_t th;
    struct task_ctx c = {fn, arg};
    pthread_attr_init(&at);
    if (pthread_attr_setstacksize(&at, (size_t)1 << 30) != 0 ||
        pthread_create(&th, &at, task_main, &c) != 0) {
        fprintf(stderr, "no se pudo crear el hilo con pila grande\n");
        exit(2);
    }
    pthread_join(th, NULL);
}

#endif /* COMMON_H */

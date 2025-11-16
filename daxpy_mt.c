// daxpy_mt.c — Multi-threaded DAXPY for gem5 SE mode
#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <pthread.h>
#include <string.h>
#include <errno.h>
#include <time.h>

typedef struct {
    double *x;
    double *y;
    double a;
    size_t start;
    size_t end;
} daxpy_args_t;

static void* daxpy_worker(void *arg) {
    daxpy_args_t *p = (daxpy_args_t*)arg;
    double *x = p->x;
    double *y = p->y;
    double a = p->a;
    for (size_t i = p->start; i < p->end; i++) {
        y[i] = a * x[i] + y[i];
    }
    return NULL;
}

static double wall_seconds() {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return ts.tv_sec + ts.tv_nsec * 1e-9;
}

int main(int argc, char **argv) {
    if (argc < 4) {
        fprintf(stderr, "Usage: %s <N> <threads> <a>\n", argv[0]);
        return 1;
    }
    size_t N = (size_t)strtoull(argv[1], NULL, 10);
    int T = atoi(argv[2]);
    double a = atof(argv[3]);
    if (T <= 0) T = 1;

    double *x = (double*)aligned_alloc(64, N * sizeof(double));
    double *y = (double*)aligned_alloc(64, N * sizeof(double));
    if (!x || !y) {
        fprintf(stderr, "alloc failed: %s\n", strerror(errno));
        return 2;
    }

    for (size_t i = 0; i < N; i++) {
        x[i] = 1.0;
        y[i] = 2.0;
    }

    pthread_t *th = (pthread_t*)malloc(T * sizeof(pthread_t));
    daxpy_args_t *args = (daxpy_args_t*)malloc(T * sizeof(daxpy_args_t));

    size_t chunk = (N + T - 1) / T;

    double t0 = wall_seconds();
    for (int t = 0; t < T; t++) {
        size_t s = (size_t)t * chunk;
        size_t e = s + chunk;
        if (e > N) e = N;
        args[t].x = x;
        args[t].y = y;
        args[t].a = a;
        args[t].start = s;
        args[t].end = e;
        pthread_create(&th[t], NULL, daxpy_worker, &args[t]);
    }
    for (int t = 0; t < T; t++) pthread_join(th[t], NULL);
    double t1 = wall_seconds();

    double sum = 0.0;
    for (size_t i = 0; i < N; i++) sum += y[i];

    printf("DAXPY done. N=%zu threads=%d a=%.4f time=%.6f s checksum=%.6f\n",
           N, T, a, t1 - t0, sum);

    free(th);
    free(args);
    free(x);
    free(y);
    return 0;
}

/* 02_rmst.c - Kaplan-Meier, RMST and the Ueno-Morita (2023) tail sensitivity analysis in C.
 * Usage: code/bin/rmst data/example.csv 24 output
 * Input CSV columns: time,event,arm (header row). arm 1 = treat (longer curve), arm 0 = control (shorter curve).
 * Writes <out>/c_main.csv (id,value), <out>/km_steps.csv, <out>/sweep.csv; prints a short summary.
 * Variance follows the survRM2 convention: sum_j A_j^2 d_j / (Y_j (Y_j - d_j)), 0 when Y_j == d_j,
 * where A_j is the KM area from event time t_j to tau.
 */
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define MAXN 100000
#define Z975 1.959963984540054 /* qnorm(0.975) */

typedef struct { double t; int e; } Obs;
typedef struct { double rmst, var; } Rmst;

static int cmp_obs(const void *a, const void *b) {
    const Obs *x = a, *y = b;
    if (x->t < y->t) return -1;
    if (x->t > y->t) return 1;
    return y->e - x->e; /* events before censorings at tied times */
}

/* KM + RMST up to tau. If steps != NULL, write the step function rows "label,time,surv". */
static Rmst km_rmst(const Obs *in, int n, double tau, FILE *steps, const char *label) {
    Obs *a = malloc(sizeof(Obs) * (size_t)n);
    double *ev_cum = malloc(sizeof(double) * (size_t)n), *ev_w = malloc(sizeof(double) * (size_t)n);
    int nev = 0, i = 0, atrisk = n;
    double surv = 1.0, tprev = 0.0, area = 0.0;
    Rmst r;
    memcpy(a, in, sizeof(Obs) * (size_t)n);
    qsort(a, (size_t)n, sizeof(Obs), cmp_obs);
    if (steps) fprintf(steps, "%s,0,1\n", label);
    while (i < n && a[i].t <= tau) {           /* risk-set traversal over distinct times */
        double t = a[i].t;
        int d = 0, c = 0;
        while (i < n && a[i].t == t) { if (a[i].e) d++; else c++; i++; }
        area += surv * (t - tprev);            /* area of the step before t */
        tprev = t;
        if (d > 0) {
            ev_cum[nev] = area;                /* area from 0 to t_j */
            ev_w[nev] = (atrisk - d == 0) ? 0.0 : (double)d / ((double)atrisk * (double)(atrisk - d));
            nev++;
            surv *= 1.0 - (double)d / (double)atrisk; /* cumulative product */
            if (steps) fprintf(steps, "%s,%.17g,%.17g\n", label, t, surv);
        }
        atrisk -= d + c;
    }
    area += surv * (tau - tprev);
    if (steps) fprintf(steps, "%s,%.17g,%.17g\n", label, tau, surv);
    r.rmst = area;
    r.var = 0.0;
    for (int j = 0; j < nev; j++) { double A = area - ev_cum[j]; r.var += A * A * ev_w[j]; }
    free(a); free(ev_cum); free(ev_w);
    return r;
}

static double p2(double z) { return erfc(fabs(z) / sqrt(2.0)); }

typedef struct { double est, lo, hi, p; } Cmp;
static Cmp cmp_diff(Rmst a, Rmst b) {
    Cmp c; double se = sqrt(a.var + b.var);
    c.est = a.rmst - b.rmst; c.lo = c.est - Z975 * se; c.hi = c.est + Z975 * se; c.p = p2(c.est / se);
    return c;
}
static Cmp cmp_ratio(Rmst a, Rmst b) {
    Cmp c; double l = log(a.rmst / b.rmst), se = sqrt(a.var / (a.rmst * a.rmst) + b.var / (b.rmst * b.rmst));
    c.est = exp(l); c.lo = exp(l - Z975 * se); c.hi = exp(l + Z975 * se); c.p = p2(l / se);
    return c;
}

static FILE *outf;
static void put(const char *id, double v) { fprintf(outf, "%s,%.17g\n", id, v); }
static void put_cmp(const char *pre, Cmp c) {
    char b[64];
    put(pre, c.est);
    snprintf(b, sizeof b, "%s_lo", pre); put(b, c.lo);
    snprintf(b, sizeof b, "%s_hi", pre); put(b, c.hi);
    snprintf(b, sizeof b, "%s_p", pre); put(b, c.p);
}

int main(int argc, char **argv) {
    static Obs g1[MAXN], g0[MAXN], m[MAXN];
    int n1 = 0, n0 = 0;
    char line[256], path[512];
    if (argc < 4) { fprintf(stderr, "usage: rmst data.csv tau outdir\n"); return 2; }
    double tau = atof(argv[2]);
    FILE *f = fopen(argv[1], "r");
    if (!f) { perror(argv[1]); return 1; }
    if (!fgets(line, sizeof line, f)) return 1; /* header */
    while (fgets(line, sizeof line, f)) {
        double t; int e, arm;
        if (sscanf(line, "%lf,%d,%d", &t, &e, &arm) != 3) continue;
        if (arm == 1 && n1 < MAXN) { g1[n1].t = t; g1[n1].e = e; n1++; }
        else if (arm == 0 && n0 < MAXN) { g0[n0].t = t; g0[n0].e = e; n0++; }
    }
    fclose(f);

    double tsrt = 0.0, tlng = 0.0;
    for (int i = 0; i < n0; i++) if (g0[i].t > tsrt) tsrt = g0[i].t;
    for (int i = 0; i < n1; i++) if (g1[i].t > tlng) tlng = g1[i].t;
    int ncens = 0;
    for (int i = 0; i < n0; i++) if (g0[i].t == tsrt && !g0[i].e) ncens++;

    snprintf(path, sizeof path, "%s/km_steps.csv", argv[3]);
    FILE *st = fopen(path, "w");
    fprintf(st, "curve,time,surv\n");
    snprintf(path, sizeof path, "%s/c_main.csv", argv[3]);
    outf = fopen(path, "w");
    fprintf(outf, "id,value\n");

    /* arm 1 at tau */
    Rmst r1 = km_rmst(g1, n1, tau, st, "arm1");
    /* arm 0 with the censored case(s) at tau_srt moved to an event at s */
    #define ARM0_AT(s, lab, stf) ({ memcpy(m, g0, sizeof(Obs) * (size_t)n0); \
        for (int i_ = 0; i_ < n0; i_++) if (m[i_].t == tsrt && !m[i_].e) { m[i_].t = (s); m[i_].e = 1; } \
        km_rmst(m, n0, tau, stf, lab); })
    Rmst m1 = ARM0_AT(tsrt, "arm0_m1", st);
    Rmst m2 = ARM0_AT(tau, "arm0_m2", st);
    /* conventional analysis at tau_srt (original data) */
    Rmst c1 = km_rmst(g1, n1, tsrt, NULL, "");
    Rmst c0 = km_rmst(g0, n0, tsrt, st, "arm0_obs");
    fclose(st);

    put("tau_srt", tsrt); put("tau_lng", tlng); put("n1", n1); put("n0", n0); put("n_cens_at_tsrt", ncens);
    put("rmst1", r1.rmst); put("rmst1_se", sqrt(r1.var));
    put("rmst0_m1", m1.rmst); put("rmst0_m1_se", sqrt(m1.var));
    put("rmst0_m2", m2.rmst); put("rmst0_m2_se", sqrt(m2.var));
    Cmp dm1 = cmp_diff(r1, m1), dm2 = cmp_diff(r1, m2), rm1 = cmp_ratio(r1, m1), rm2 = cmp_ratio(r1, m2);
    Cmp cd = cmp_diff(c1, c0), cr = cmp_ratio(c1, c0);
    put_cmp("diff_m1", dm1); put_cmp("diff_m2", dm2); put_cmp("ratio_m1", rm1); put_cmp("ratio_m2", rm2);
    put("conv_rmst1", c1.rmst); put("conv_rmst1_se", sqrt(c1.var));
    put("conv_rmst0", c0.rmst); put("conv_rmst0_se", sqrt(c0.var));
    put_cmp("conv_diff", cd); put_cmp("conv_ratio", cr);
    fclose(outf);

    /* tail sweep: event at s for s = tau_srt .. tau by 0.1 (endpoints exact) */
    snprintf(path, sizeof path, "%s/sweep.csv", argv[3]);
    FILE *sw = fopen(path, "w");
    fprintf(sw, "s,rmst0,diff,diff_lo,diff_hi,diff_p,ratio,ratio_lo,ratio_hi,ratio_p\n");
    int nstep = (int)floor((tau - tsrt) * 10.0 + 1e-9);
    for (int k = 0; k <= nstep + 1; k++) {
        double s = (k > nstep) ? tau : tsrt + k / 10.0;
        if (k > nstep && fabs(tsrt + nstep / 10.0 - tau) < 1e-12) break;
        Rmst r0 = ARM0_AT(s, "", NULL);
        Cmp d = cmp_diff(r1, r0), q = cmp_ratio(r1, r0);
        fprintf(sw, "%.17g,%.17g,%.17g,%.17g,%.17g,%.17g,%.17g,%.17g,%.17g,%.17g\n",
                s, r0.rmst, d.est, d.lo, d.hi, d.p, q.est, q.lo, q.hi, q.p);
    }
    fclose(sw);

    printf("n1=%d n0=%d tau=%g tau_srt=%g tau_lng=%g censored_at_tsrt=%d\n", n1, n0, tau, tsrt, tlng, ncens);
    printf("RMST arm1 %.6f (se %.6f) | arm0 M1 %.6f (se %.6f) | arm0 M2 %.6f (se %.6f)\n",
           r1.rmst, sqrt(r1.var), m1.rmst, sqrt(m1.var), m2.rmst, sqrt(m2.var));
    printf("diff M1 %.6f [%.6f, %.6f] p=%.6g\n", dm1.est, dm1.lo, dm1.hi, dm1.p);
    printf("diff M2 %.6f [%.6f, %.6f] p=%.6g\n", dm2.est, dm2.lo, dm2.hi, dm2.p);
    printf("ratio M1 %.6f [%.6f, %.6f] p=%.6g\n", rm1.est, rm1.lo, rm1.hi, rm1.p);
    printf("ratio M2 %.6f [%.6f, %.6f] p=%.6g\n", rm2.est, rm2.lo, rm2.hi, rm2.p);
    printf("conventional tau_srt: diff %.6f [%.6f, %.6f] p=%.6g ratio %.6f p=%.6g\n",
           cd.est, cd.lo, cd.hi, cd.p, cr.est, cr.p);
    return 0;
}

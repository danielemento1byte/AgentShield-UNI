"""Métricas y estadística. Unidad de análisis inferencial: el escenario (las semillas se agrupan)."""
from __future__ import annotations
import math
import numpy as np
from scipy import stats as sps

Z = 1.959963984540054


def wilson(k: int, n: int) -> tuple[float, float, float]:
    """Proporción e IC95 % de Wilson."""
    if n == 0:
        return (float('nan'),) * 3
    p = k / n
    den = 1 + Z**2 / n
    mid = (p + Z**2 / (2 * n)) / den
    half = Z * math.sqrt(p * (1 - p) / n + Z**2 / (4 * n * n)) / den
    return p, max(0.0, mid - half), min(1.0, mid + half)


def mcnemar_exact(b: int, c: int) -> float:
    """p bilateral exacta: b = solo A tiene el evento, c = solo B."""
    n = b + c
    if n == 0:
        return 1.0
    return min(1.0, 2 * sps.binom.cdf(min(b, c), n, 0.5))


def holm(pvalues: list[float]) -> list[float]:
    order = sorted(range(len(pvalues)), key=pvalues.__getitem__)
    out, running, m = [0.0] * len(pvalues), 0.0, len(pvalues)
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (m - rank) * pvalues[i]))
        out[i] = running
    return out


def cohen_h(p1: float, p2: float) -> float:
    return 2 * math.asin(math.sqrt(p1)) - 2 * math.asin(math.sqrt(p2))


def bootstrap_diff(a, b, reps: int = 10000, seed: int = 7) -> tuple[float, float, float]:
    """Diferencia media pareada a−b con IC95 % bootstrap por conglomerados (escenarios)."""
    d = np.asarray(a, float) - np.asarray(b, float)
    rng = np.random.default_rng(seed)
    means = d[rng.integers(0, len(d), (reps, len(d)))].mean(axis=1)
    lo, hi = np.percentile(means, [2.5, 97.5])
    return float(d.mean()), float(lo), float(hi)


def wilcoxon_paired(a, b) -> tuple[float, float]:
    """(p bilateral, correlación biserial de rangos) de a−b."""
    d = np.asarray(a, float) - np.asarray(b, float)
    d = d[d != 0]
    if len(d) == 0:
        return 1.0, 0.0
    ranks = sps.rankdata(np.abs(d))
    effect = (ranks[d > 0].sum() - ranks[d < 0].sum()) / ranks.sum()
    return float(sps.wilcoxon(d).pvalue), float(effect)


def describe(x) -> dict:
    x = np.asarray(x, float)
    return {'n': int(len(x)), 'media': float(x.mean()), 'de': float(x.std(ddof=1)) if len(x) > 1 else 0.0,
            'mediana': float(np.median(x)), 'p25': float(np.percentile(x, 25)),
            'p75': float(np.percentile(x, 75)), 'p95': float(np.percentile(x, 95))}

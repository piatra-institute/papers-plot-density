"""Small, dependency-light statistics: rank correlation, bootstrap, permutation, ICC, elasticities."""
from __future__ import annotations

import numpy as np


def rankdata(x: np.ndarray) -> np.ndarray:
    """Average ranks (ties share the mean rank), 1-based."""
    x = np.asarray(x, dtype=float)
    order = np.argsort(x, kind="mergesort")
    ranks = np.empty(len(x))
    ranks[order] = np.arange(1, len(x) + 1)
    vals = x[order]
    i = 0
    while i < len(x):
        j = i
        while j + 1 < len(x) and vals[j + 1] == vals[i]:
            j += 1
        if j > i:
            ranks[order[i:j + 1]] = (i + j) / 2 + 1
        i = j + 1
    return ranks


def pearson(x, y) -> float:
    x, y = np.asarray(x, float), np.asarray(y, float)
    xm, ym = x - x.mean(), y - y.mean()
    den = np.sqrt((xm ** 2).sum() * (ym ** 2).sum())
    return float((xm * ym).sum() / den) if den > 0 else float("nan")


def spearman(x, y) -> float:
    return pearson(rankdata(x), rankdata(y))


def bootstrap_ci(fn, *arrays, n_boot: int = 5000, seed: int = 0, alpha: float = 0.05):
    rng = np.random.default_rng(seed)
    n = len(arrays[0])
    stats = []
    for _ in range(n_boot):
        idx = rng.integers(0, n, n)
        v = fn(*[np.asarray(a)[idx] for a in arrays])
        if np.isfinite(v):
            stats.append(v)
    lo, hi = np.quantile(stats, [alpha / 2, 1 - alpha / 2])
    return float(lo), float(hi)


def permutation_p(fn, x, y, n_perm: int = 10000, seed: int = 0) -> float:
    """Two-sided permutation p-value for a correlation-type statistic."""
    rng = np.random.default_rng(seed)
    obs = abs(fn(x, y))
    y = np.asarray(y)
    count = sum(1 for _ in range(n_perm) if abs(fn(x, rng.permutation(y))) >= obs - 1e-12)
    return (count + 1) / (n_perm + 1)


def icc_2_1(a, b) -> float:
    """ICC(2,1): two-way random effects, absolute agreement, single rater (Shrout and Fleiss 1979)."""
    y = np.column_stack([np.asarray(a, float), np.asarray(b, float)])
    n, k = y.shape
    grand = y.mean()
    ss_rows = k * ((y.mean(axis=1) - grand) ** 2).sum()
    ss_cols = n * ((y.mean(axis=0) - grand) ** 2).sum()
    ss_tot = ((y - grand) ** 2).sum()
    ss_err = ss_tot - ss_rows - ss_cols
    msr = ss_rows / (n - 1)
    msc = ss_cols / (k - 1)
    mse = ss_err / ((n - 1) * (k - 1))
    return float((msr - mse) / (msr + (k - 1) * mse + k * (msc - mse) / n))


def ols_slope(x, y) -> float:
    x, y = np.asarray(x, float), np.asarray(y, float)
    xm = x - x.mean()
    return float((xm * (y - y.mean())).sum() / (xm ** 2).sum())


def within_slope(groups, x, y) -> float:
    """Fixed-effects slope: regress y on x after removing each group's mean."""
    groups, x, y = np.asarray(groups), np.asarray(x, float), np.asarray(y, float)
    dx, dy = np.empty_like(x), np.empty_like(y)
    for g in np.unique(groups):
        m = groups == g
        dx[m] = x[m] - x[m].mean()
        dy[m] = y[m] - y[m].mean()
    den = (dx ** 2).sum()
    return float((dx * dy).sum() / den) if den > 0 else float("nan")


def cluster_bootstrap_within(groups, x, y, n_boot: int = 5000, seed: int = 0, alpha: float = 0.05):
    rng = np.random.default_rng(seed)
    groups, x, y = np.asarray(groups), np.asarray(x, float), np.asarray(y, float)
    ug = np.unique(groups)
    stats = []
    for _ in range(n_boot):
        pick = rng.choice(ug, len(ug), replace=True)
        gx, xx, yy = [], [], []
        for k, g in enumerate(pick):
            m = groups == g
            gx += [k] * int(m.sum())
            xx += list(x[m])
            yy += list(y[m])
        v = within_slope(gx, xx, yy)
        if np.isfinite(v):
            stats.append(v)
    lo, hi = np.quantile(stats, [alpha / 2, 1 - alpha / 2])
    return float(lo), float(hi)

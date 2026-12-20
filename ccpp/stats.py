"""Pure-stdlib descriptive statistics, non-parametric tests, and scaling fits."""

from __future__ import annotations

from dataclasses import dataclass
from math import erfc, log10, sqrt
from statistics import median, quantiles
from typing import Sequence


@dataclass(frozen=True)
class WilcoxonResult:
    n_pairs: int
    n_nonzero: int
    w_plus: float
    w_minus: float
    statistic: float
    p_value: float
    median_diff: float
    effect_size_r: float
    method: str


@dataclass(frozen=True)
class MannWhitneyResult:
    n_x: int
    n_y: int
    u_statistic: float
    p_value: float
    median_x: float
    median_y: float
    effect_size_r: float
    method: str


@dataclass(frozen=True)
class ScalingFit:
    count: int
    slope: float
    intercept: float
    r_squared: float


def iqr(values: Sequence[float]) -> float:
    """Interquartile range (Q3 - Q1) using inclusive quartiles."""
    if len(values) < 2:
        return 0.0
    q1, _, q3 = quantiles(values, n=4, method="inclusive")
    return float(q3 - q1)


def _midranks(values: Sequence[float]) -> tuple[list[float], list[int]]:
    indexed = sorted(enumerate(values), key=lambda item: item[1])
    ranks = [0.0] * len(values)
    tie_sizes: list[int] = []
    pos = 0
    while pos < len(indexed):
        end = pos + 1
        while end < len(indexed) and indexed[end][1] == indexed[pos][1]:
            end += 1
        avg_rank = 0.5 * (pos + 1 + end)
        for idx in range(pos, end):
            ranks[indexed[idx][0]] = avg_rank
        if end - pos > 1:
            tie_sizes.append(end - pos)
        pos = end
    return ranks, tie_sizes


def _exact_wilcoxon_two_sided(doubled_ranks: list[int], target_doubled: int) -> float:
    total = sum(doubled_ranks)
    counts = [0] * (total + 1)
    counts[0] = 1
    running_max = 0
    for r in doubled_ranks:
        for s in range(running_max, -1, -1):
            c = counts[s]
            if c:
                counts[s + r] += c
        running_max += r
    tail = sum(counts[: target_doubled + 1])
    p_two_sided = 2.0 * tail / (1 << len(doubled_ranks))
    return min(1.0, p_two_sided)


def wilcoxon_signed_rank(x: Sequence[float], y: Sequence[float]) -> WilcoxonResult:
    """Two-sided Wilcoxon signed-rank test on paired observations (x_i - y_i).

    Uses exact distribution via DP for n_nonzero <= 20 (including tied ranks)
    and normal approximation with tie + continuity correction for n_nonzero > 20.
    """
    if len(x) != len(y):
        raise ValueError("Paired samples must have identical length")
    if not x:
        raise ValueError("Paired samples must be non-empty")

    diffs = [float(a) - float(b) for a, b in zip(x, y)]
    med_diff = float(median(diffs))
    nonzero = [d for d in diffs if d != 0.0]
    n = len(nonzero)
    if n == 0:
        return WilcoxonResult(len(x), 0, 0.0, 0.0, 0.0, 1.0, med_diff, 0.0, "degenerate")

    abs_vals = [abs(d) for d in nonzero]
    ranks, tie_sizes = _midranks(abs_vals)
    w_plus = sum(r for d, r in zip(nonzero, ranks) if d > 0)
    w_minus = sum(r for d, r in zip(nonzero, ranks) if d < 0)
    w_stat = min(w_plus, w_minus)
    total_rank_sum = w_plus + w_minus
    effect_r = (w_plus - w_minus) / total_rank_sum if total_rank_sum > 0 else 0.0

    if n <= 20:
        doubled_ranks = [int(round(2.0 * r)) for r in ranks]
        p_val = _exact_wilcoxon_two_sided(doubled_ranks, int(round(2.0 * w_stat)))
        method = "exact"
    else:
        mean_w = n * (n + 1) / 4.0
        tie_corr = sum(t * (t * t - 1) for t in tie_sizes) / 48.0
        var_w = n * (n + 1) * (2 * n + 1) / 24.0 - tie_corr
        if var_w <= 0.0:
            p_val = 1.0
        else:
            z = (abs(w_stat - mean_w) - 0.5) / sqrt(var_w)
            p_val = min(1.0, erfc(max(0.0, z) / sqrt(2.0)))
        method = "normal_approx"

    return WilcoxonResult(
        n_pairs=len(x),
        n_nonzero=n,
        w_plus=w_plus,
        w_minus=w_minus,
        statistic=w_stat,
        p_value=p_val,
        median_diff=med_diff,
        effect_size_r=effect_r,
        method=method,
    )


def mann_whitney_u(x: Sequence[float], y: Sequence[float]) -> MannWhitneyResult:
    """Two-sided Mann-Whitney U test with midranks and tie correction."""
    if not x or not y:
        raise ValueError("Both samples must be non-empty")
    nx, ny = len(x), len(y)
    combined = [float(v) for v in x] + [float(v) for v in y]
    ranks, tie_sizes = _midranks(combined)
    r_x = sum(ranks[:nx])
    u_x = r_x - nx * (nx + 1) / 2.0
    u_y = nx * ny - u_x
    u_stat = min(u_x, u_y)
    effect_r = (u_x - u_y) / (nx * ny)

    n_total = nx + ny
    mean_u = nx * ny / 2.0
    tie_term = sum(t * (t * t - 1) for t in tie_sizes) / (n_total * (n_total - 1)) if n_total > 1 else 0.0
    var_u = (nx * ny / 12.0) * ((n_total + 1) - tie_term)
    if var_u <= 0.0:
        p_val = 1.0
    else:
        z = (abs(u_stat - mean_u) - 0.5) / sqrt(var_u)
        p_val = min(1.0, erfc(max(0.0, z) / sqrt(2.0)))

    return MannWhitneyResult(
        n_x=nx,
        n_y=ny,
        u_statistic=u_stat,
        p_value=p_val,
        median_x=float(median(x)),
        median_y=float(median(y)),
        effect_size_r=effect_r,
        method="normal_approx",
    )


def log_log_slope(xs: Sequence[float], ys: Sequence[float]) -> ScalingFit | None:
    """Fit log10(y) = intercept + slope * log10(x) via ordinary least squares."""
    pairs = [(log10(x), log10(y)) for x, y in zip(xs, ys) if x > 0 and y > 0]
    n = len(pairs)
    if n < 2:
        return None
    mean_lx = sum(lx for lx, _ in pairs) / n
    mean_ly = sum(ly for _, ly in pairs) / n
    sxx = sum((lx - mean_lx) ** 2 for lx, _ in pairs)
    if sxx <= 0.0:
        return None
    sxy = sum((lx - mean_lx) * (ly - mean_ly) for lx, ly in pairs)
    syy = sum((ly - mean_ly) ** 2 for _, ly in pairs)
    slope = sxy / sxx
    intercept = mean_ly - slope * mean_lx
    if syy <= 0.0:
        r_squared = 1.0
    else:
        ss_res = sum((ly - (intercept + slope * lx)) ** 2 for lx, ly in pairs)
        r_squared = max(0.0, 1.0 - ss_res / syy)
    return ScalingFit(count=n, slope=slope, intercept=intercept, r_squared=r_squared)

"""A/B test analysis on the dbt mart fct_experiment_users.

Checks, in the order an analyst would run them:
1. Sample ratio mismatch (SRM): is the 50/50 split real?
2. Primary metric: user conversion (any dealer lead), two-proportion z-test.
3. Secondary metric: lead revenue per user, Welch t-test, CUPED and bootstrap CI.
4. Power: minimum detectable effect for this sample size.
5. Segments: lift by market and device, with Holm correction.
6. Novelty: treatment lift in week 1 vs weeks 2-3.
Writes reports/experiment_readout.md.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "warehouse.duckdb"
REPORT = ROOT / "reports" / "experiment_readout.md"
ALPHA = 0.05


@dataclass
class TestResult:
    metric: str
    control: float
    treatment: float
    rel_lift: float
    ci_low: float
    ci_high: float
    p_value: float


def srm_check(n_control: int, n_treatment: int) -> float:
    """Chi-square goodness of fit against an expected 50/50 split."""
    total = n_control + n_treatment
    return stats.chisquare([n_control, n_treatment], [total / 2, total / 2]).pvalue


def two_prop_ztest(x_c: int, n_c: int, x_t: int, n_t: int) -> TestResult:
    p_c, p_t = x_c / n_c, x_t / n_t
    pooled = (x_c + x_t) / (n_c + n_t)
    se_pooled = np.sqrt(pooled * (1 - pooled) * (1 / n_c + 1 / n_t))
    z = (p_t - p_c) / se_pooled
    p_value = 2 * (1 - stats.norm.cdf(abs(z)))
    se = np.sqrt(p_c * (1 - p_c) / n_c + p_t * (1 - p_t) / n_t)
    zc = stats.norm.ppf(1 - ALPHA / 2)
    diff = p_t - p_c
    return TestResult("conversion", p_c, p_t, diff / p_c,
                      (diff - zc * se) / p_c, (diff + zc * se) / p_c, p_value)


def cuped(y: np.ndarray, x: np.ndarray) -> np.ndarray:
    """CUPED: remove the part of y explained by pre-period covariate x."""
    theta = np.cov(y, x, ddof=1)[0, 1] / np.var(x, ddof=1)
    return y - theta * (x - x.mean())


def welch(y_c: np.ndarray, y_t: np.ndarray, name: str) -> TestResult:
    m_c, m_t = y_c.mean(), y_t.mean()
    t = stats.ttest_ind(y_t, y_c, equal_var=False)
    se = np.sqrt(y_c.var(ddof=1) / len(y_c) + y_t.var(ddof=1) / len(y_t))
    zc = stats.norm.ppf(1 - ALPHA / 2)
    diff = m_t - m_c
    return TestResult(name, m_c, m_t, diff / m_c,
                      (diff - zc * se) / m_c, (diff + zc * se) / m_c, t.pvalue)


def bootstrap_rel_lift(y_c: np.ndarray, y_t: np.ndarray, n_boot: int = 2000,
                       seed: int = 7) -> tuple[float, float]:
    rng = np.random.default_rng(seed)
    lifts = np.empty(n_boot)
    for i in range(n_boot):
        c = rng.choice(y_c, len(y_c))
        t = rng.choice(y_t, len(y_t))
        lifts[i] = t.mean() / c.mean() - 1
    return float(np.percentile(lifts, 2.5)), float(np.percentile(lifts, 97.5))


def mde_relative(p_base: float, n_per_arm: int, power: float = 0.8) -> float:
    """Smallest relative lift in a conversion rate detectable at this n."""
    z_a = stats.norm.ppf(1 - ALPHA / 2)
    z_b = stats.norm.ppf(power)
    abs_mde = (z_a + z_b) * np.sqrt(2 * p_base * (1 - p_base) / n_per_arm)
    return abs_mde / p_base


def holm(p_values: list[float]) -> list[float]:
    """Holm-Bonferroni adjusted p-values, same order as input."""
    m = len(p_values)
    order = np.argsort(p_values)
    adj = np.empty(m)
    running = 0.0
    for rank, idx in enumerate(order):
        running = max(running, (m - rank) * p_values[idx])
        adj[idx] = min(1.0, running)
    return adj.tolist()


def load() -> tuple[pd.DataFrame, pd.DataFrame]:
    con = duckdb.connect(str(DB), read_only=True)
    users = con.execute("select * from fct_experiment_users").df()
    daily = con.execute("select * from fct_daily_variant_metrics").df()
    con.close()
    return users, daily


def pct(x: float) -> str:
    return f"{x * 100:+.1f}%"


def main() -> None:
    users, daily = load()
    c = users[users.variant == "control"]
    t = users[users.variant == "treatment"]

    srm_p = srm_check(len(c), len(t))
    conv = two_prop_ztest(int(c.converted.sum()), len(c), int(t.converted.sum()), len(t))

    rev_raw = welch(c.lead_revenue_eur.to_numpy(), t.lead_revenue_eur.to_numpy(), "revenue/user")
    y = users.lead_revenue_eur.to_numpy()
    y_adj = cuped(y, users.pre_lead_revenue_eur.to_numpy().astype(float))
    is_t = (users.variant == "treatment").to_numpy()
    rev_cuped = welch(y_adj[~is_t], y_adj[is_t], "revenue/user (CUPED)")
    var_cut = 1 - y_adj.var() / y.var()
    boot_lo, boot_hi = bootstrap_rel_lift(c.lead_revenue_eur.to_numpy(), t.lead_revenue_eur.to_numpy())

    mde = mde_relative(conv.control, min(len(c), len(t)))

    seg_rows = []
    for col in ["market", "device"]:
        for val, g in users.groupby(col):
            gc, gt = g[g.variant == "control"], g[g.variant == "treatment"]
            r = two_prop_ztest(int(gc.converted.sum()), len(gc), int(gt.converted.sum()), len(gt))
            seg_rows.append({"segment": f"{col}={val}", "n": len(g), "control": r.control,
                             "treatment": r.treatment, "lift": r.rel_lift, "p": r.p_value})
    seg = pd.DataFrame(seg_rows)
    seg["p_holm"] = holm(seg.p.tolist())

    start = daily.metric_date.min()
    daily["week1"] = (pd.to_datetime(daily.metric_date) - pd.to_datetime(start)).dt.days < 7
    wk = daily.groupby(["week1", "variant"])[["leads", "sessions"]].sum()
    wk["rate"] = wk.leads / wk.sessions
    lift_w1 = wk.loc[(True, "treatment"), "rate"] / wk.loc[(True, "control"), "rate"] - 1
    lift_w23 = wk.loc[(False, "treatment"), "rate"] / wk.loc[(False, "control"), "rate"] - 1

    ship = srm_p > 0.01 and conv.p_value < ALPHA and conv.ci_low > 0
    lines = [
        "# Experiment readout: search ranking v2",
        "",
        f"Users: control {len(c):,}, treatment {len(t):,}. Test ran 21 days.",
        "",
        "## 1. Sample ratio check",
        f"Chi-square p = {srm_p:.3f}. " + ("Split looks healthy." if srm_p > 0.01
                                           else "SRM detected: do not trust results until the assignment bug is found."),
        "",
        "## 2. Primary metric: user conversion (any dealer lead)",
        "| Control | Treatment | Relative lift | 95% CI | p-value |",
        "|---|---|---|---|---|",
        f"| {conv.control:.4f} | {conv.treatment:.4f} | {pct(conv.rel_lift)} | "
        f"{pct(conv.ci_low)} to {pct(conv.ci_high)} | {conv.p_value:.4f} |",
        "",
        "## 3. Secondary metric: lead revenue per user (EUR)",
        "| Method | Control | Treatment | Relative lift | 95% CI | p-value |",
        "|---|---|---|---|---|---|",
    ]
    for r in (rev_raw, rev_cuped):
        lines.append(f"| {r.metric} | {r.control:.3f} | {r.treatment:.3f} | {pct(r.rel_lift)} | "
                     f"{pct(r.ci_low)} to {pct(r.ci_high)} | {r.p_value:.4f} |")
    lines += [
        "",
        f"CUPED on pre-period lead revenue cut metric variance by {var_cut * 100:.1f}%. "
        f"Bootstrap 95% CI for raw revenue lift: {pct(boot_lo)} to {pct(boot_hi)}.",
        "",
        "## 4. Power",
        f"With about {min(len(c), len(t)):,} users per arm and base conversion {conv.control:.2%}, "
        f"the minimum detectable relative lift at 80% power is {mde * 100:.1f}%.",
        "",
        "## 5. Segments (conversion, Holm-adjusted)",
        "| Segment | Users | Control | Treatment | Lift | p | p (Holm) |",
        "|---|---|---|---|---|---|---|",
    ]
    for s in seg.itertuples():
        lines.append(f"| {s.segment} | {s.n:,} | {s.control:.4f} | {s.treatment:.4f} | "
                     f"{pct(s.lift)} | {s.p:.3f} | {s.p_holm:.3f} |")
    lines += [
        "",
        "Segment results are for diagnosis only. The test was not sized to read each segment.",
        "",
        "## 6. Novelty check (leads per session)",
        f"Treatment lift in week 1: {pct(lift_w1)}. Weeks 2-3: {pct(lift_w23)}. "
        + ("Lift fades after week 1, so part of the early gain is novelty." if lift_w1 > lift_w23
           else "No sign of a novelty effect."),
        "",
        "## Recommendation",
        ("Ship. The primary metric improved, the CI excludes zero and the split is healthy. "
         "Keep monitoring weeks 2-3 level, since week 1 was inflated." if ship else
         "Do not ship yet. The primary metric result is not conclusive."),
    ]
    REPORT.parent.mkdir(exist_ok=True)
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()

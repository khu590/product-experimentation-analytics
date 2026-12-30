import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from ab_analysis import bootstrap_rel_lift, cuped, holm, mde_relative, srm_check, two_prop_ztest  # noqa: E402
from generate_data import bucket  # noqa: E402


def test_srm_flags_a_broken_split():
    assert srm_check(5000, 5000) > 0.9
    assert srm_check(5000, 5400) < 0.001


def test_ztest_matches_known_values():
    r = two_prop_ztest(100, 1000, 130, 1000)
    assert r.rel_lift == pytest.approx(0.30)
    assert 0.03 < r.p_value < 0.05


def test_ztest_no_difference():
    r = two_prop_ztest(150, 1000, 150, 1000)
    assert r.p_value == pytest.approx(1.0)
    assert r.ci_low < 0 < r.ci_high


def test_cuped_keeps_mean_and_cuts_variance():
    rng = np.random.default_rng(0)
    x = rng.normal(10, 3, 5000)
    y = 2 * x + rng.normal(0, 1, 5000)
    y_adj = cuped(y, x)
    assert y_adj.mean() == pytest.approx(y.mean())
    assert y_adj.var() < 0.1 * y.var()


def test_holm_is_monotone_and_capped():
    adj = holm([0.01, 0.04, 0.03, 0.5])
    assert adj[0] == pytest.approx(0.04)
    assert all(a <= 1 for a in adj)
    assert adj[3] == pytest.approx(0.5)


def test_mde_shrinks_with_sample_size():
    assert mde_relative(0.15, 40_000) < mde_relative(0.15, 10_000)


def test_bootstrap_ci_contains_true_lift():
    rng = np.random.default_rng(1)
    c = rng.exponential(1.0, 4000)
    t = rng.exponential(1.1, 4000)
    lo, hi = bootstrap_rel_lift(c, t, n_boot=500)
    assert lo < 0.10 < hi


def test_bucketing_is_deterministic_and_balanced():
    assert bucket(123) == bucket(123)
    share = np.mean([bucket(i) == "treatment" for i in range(20_000)])
    assert 0.48 < share < 0.52

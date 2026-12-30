"""Economic voting (section 16): timing rules and the permutation tests, on synthetic data (no network)."""
import numpy as np
import pandas as pd

import economic_voting as ev


def test_timing_rules():
    T = pd.Timestamp
    assert ev.monsoon_year(T("2022-02-10")) == 2021 and ev.monsoon_year(T("2020-11-07")) == 2020
    assert ev.fy_before(T("2022-02-10")) == 2021 and ev.fy_before(T("2023-05-10")) == 2023
    assert ev.rain_state("Andhra Pradesh", 2009) == "Andhra Pradesh (undivided)" and ev.rain_state("Andhra Pradesh", 2019) == "Andhra Pradesh"


def _synthetic(effect, n_years=12, per_year=6, seed=1):
    rng = np.random.default_rng(seed)
    rows = []
    for y in range(2005, 2005 + n_years):
        for s in range(per_year):
            x = rng.normal(0, 20)
            p = 1 / (1 + np.exp(-effect * x / 20))
            rows.append({"poll_year": y, "departure_pct": x, "ret": int(rng.random() < p)})
    return pd.DataFrame(rows)


def test_permutation_finds_a_planted_effect_and_not_a_null():
    rng = np.random.default_rng(0)
    r, p, n = ev.perm_within(_synthetic(2.5), "departure_pct", +1, rng, reps=500)
    assert r > 0.3 and p < 0.01 and n == 72
    r0, p0, _ = ev.perm_within(_synthetic(0.0, seed=3), "departure_pct", +1, rng, reps=500)
    assert p0 > 0.05


def test_holm_adjustment():
    assert np.allclose(ev.holm(np.array([0.01, 0.04, 0.03])), [0.03, 0.06, 0.06])

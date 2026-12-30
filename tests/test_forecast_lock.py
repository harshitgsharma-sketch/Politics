"""Locked forecasts never change: every row in knowledge/forecasts.lock must still be in forecasts.csv unchanged."""
import hashlib

import pandas as pd

from conftest import REPO


def test_locked_rows_unchanged():
    F = pd.read_csv(REPO / "knowledge/forecasts.csv", dtype=str).set_index("id")
    for line in (REPO / "knowledge/forecasts.lock").read_text().splitlines():
        if line.startswith("#") or not line.strip():
            continue
        fid, made_on, p, h = line.split(",")
        assert fid in F.index, f"locked forecast {fid} was removed"
        r = F.loc[fid]
        assert (r.made_on, r.p) == (made_on, p), f"locked forecast {fid} changed"
        assert hashlib.sha256("|".join([r.question, r.p, r.resolution_rule, r.resolves_by]).encode()).hexdigest()[:16] == h


def test_every_forecast_is_locked():
    F = pd.read_csv(REPO / "knowledge/forecasts.csv", dtype=str)
    locked = {l.split(",")[0] for l in (REPO / "knowledge/forecasts.lock").read_text().splitlines() if l and not l.startswith("#")}
    assert set(F.id) <= locked, "new forecast rows must be added to knowledge/forecasts.lock in the same commit"

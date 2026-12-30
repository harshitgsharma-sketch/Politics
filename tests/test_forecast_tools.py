"""Exit-poll correction rule R1, exit-poll night, results-time scoring and the 2027 model (fixtures, no network)."""
import numpy as np
import pandas as pd

from exitpoll import correct, fit

HDR = "election,total_seats,majority,pollster,alliance,proj_low,proj_high,actual"


def _hist():
    rows = [HDR]
    # 4 past elections, 100 seats: pollster P always under-states its leader by 10 seats, Q by 2
    for e in "ABCD":
        rows += [f"{e},100,51,P,X,45,55,60", f"{e},100,51,P,Y,40,50,40",
                 f"{e},100,51,Q,X,52,56,60", f"{e},100,51,Q,Y,40,44,40"]
    return pd.read_csv(pd.io.common.StringIO("\n".join(rows)))


def test_fit_uses_pollster_specific_bias_with_four_elections():
    m = fit(_hist())
    assert m["pollster_b"] == {"P": 10.0, "Q": 6.0}
    assert m["n_elections"] == 4


def test_correct_moves_leader_and_keeps_total():
    m = fit(_hist())
    polls = pd.read_csv(pd.io.common.StringIO("\n".join([HDR, "N,100,51,P,X,45,55,", "N,100,51,P,Y,40,50,",
                                                          "N,100,51,R,Y,50,60,", "N,100,51,R,X,35,45,"])))
    C, pop = correct(polls, m)
    p = C[C.pollster == "P"].set_index("alliance")
    assert p.loc["X", "corr_mid"] == 60 and p.loc["X", "b_source"] == "pollster"
    assert abs(p.corr_mid.sum() - p.raw_mid.sum()) < 1e-9  # pro-rata reduction of the others
    r = C[C.pollster == "R"].set_index("alliance")
    assert r.loc["Y", "b_source"] == "pooled"  # unknown pollster -> pooled median
    assert set(pop.alliance) == {"X", "Y"}


def test_exit_poll_night_and_results_scoring_end_to_end(sandbox):
    sandbox.copy("tools/exitpoll.py", "tools/exit_poll_night.py", "tools/score_results.py", "data/exit_polls",
                 "knowledge/predictions.csv")
    sandbox.write("knowledge/forecasts.csv", "\n".join([
        "id,made_on,forecaster,question,p,resolution_rule,resolves_by,outcome,resolved_on,source,notes",
        "goa-2027-bjp-majority-model,2026-12-30,m,q,0.33,BJP wins 21 or more of 40 seats in the ECI final result,2027-04-30,,,s,n",
    ]) + "\n")
    sandbox.write("raw.csv", "\n".join(["election,total_seats,majority,pollster,alliance,proj_low,proj_high",
                                        "2027 Goa,40,21,Axis My India,BJP,18,22", "2027 Goa,40,21,Axis My India,INC,12,16",
                                        "2027 Goa,40,21,NewPoll,BJP,15,19", "2027 Goa,40,21,NewPoll,INC,14,18"]) + "\n")
    out = sandbox.run("tools/exit_poll_night.py", "raw.csv", "--slug", "2027-goa").stdout
    assert "WARNING: R1 was not validated" in out  # no rule file in the sandbox -> treated as not validated
    assert (sandbox.root / "research/exit_polls_night/2027-goa_corrected.csv").exists()
    sandbox.write("res.csv", "party,seats\nBJP,23\nINC,12\n")
    out = sandbox.run("tools/score_results.py", "--state", "Goa", "--year", "2027", "--results", "res.csv", "--govt", "BJP", "--write").stdout
    assert "goa-2027-bjp-majority-model" in out and "outcome=1" in out and "Brier 0.449" in out
    F = pd.read_csv(sandbox.root / "knowledge/forecasts.csv")
    assert F.outcome.iloc[0] == 1 and F.p.iloc[0] == 0.33


def test_incumbent_margin_change_definition():
    import forecast_2027 as M
    E = pd.DataFrame({"key": ["2010 S", "2015 S"], "state": ["S", "S"], "year": [2010, 2015], "poll_start": ["", ""],
                      "incumbent_party": ["", "AAA"]})
    P = pd.DataFrame({"key": ["2010 S", "2010 S", "2015 S", "2015 S"], "party": ["AAA", "BBB", "AAA", "BBB"],
                      "vote_pct": [40.0, 30.0, 35.0, 38.0]})
    d = M.incumbent_margin_changes(P, E)
    # 2015: AAA - BBB = -3; 2010: +10 -> change -13
    assert len(d) == 1 and d.d.iloc[0] == -13 and d.rival.iloc[0] == "BBB"


def test_up_bloc_margin_reclassifies_allies():
    import forecast_2027 as M
    d = pd.DataFrame({"winner_party": ["Rashtriya Lok Dal", "Samajwadi Party"], "runner_party": ["Bharatiya Janata Party", "Bahujan Samaj Party"],
                      "winner_pct": [45.0, 40.0], "runner_pct": [40.0, 30.0]})
    m, clean, n, p, other = M.bloc_margin(d, M.NDA_NOW, M.PDA_NOW)
    assert m.iloc[0] == 5.0  # RLD is NDA in 2027: an NDA-held seat
    assert m.iloc[1] == -10.0 and not clean.iloc[1]
    assert np.isnan(n.iloc[1]) and p.iloc[1] == 40.0

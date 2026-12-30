"""End-to-end tests of the analysis scripts on small fixtures with answers worked out by hand."""
import numpy as np
import pandas as pd


def test_exit_polls_counts_understatement_and_coverage(sandbox):
    # 3 elections x 2 pollsters x 2 alliances. The winner (A) is under-stated in every poll.
    rows = ["election,total_seats,majority,pollster,alliance,proj_low,proj_high,actual"]
    for e, act_a, act_b in [("E1", 70, 30), ("E2", 60, 40), ("E3", 80, 20)]:
        rows += [f"{e},100,51,Axis My India,A,50,60,{act_a}", f"{e},100,51,Axis My India,B,40,50,{act_b}",
                 f"{e},100,51,PollCo,A,45,55,{act_a}", f"{e},100,51,PollCo,B,45,55,{act_b}"]
    sandbox.copy("analysis/exit_polls.py").write("data/exit_polls/exit_polls_2024_2026.csv", "\n".join(rows) + "\n")
    out = sandbox.run("analysis/exit_polls.py").stdout
    assert "Elections where the median poll under-stated the winner: 3/3" in out
    pp = pd.read_csv(sandbox.root / "research/results/exit_polls_by_pollster_election.csv")
    assert len(pp) == 6
    assert (pp.winner_err > 0).all()
    # E2 Axis: A actual 60 inside 50-60 and B 40 inside 40-50 -> the only fully covered poll
    assert pp.all_covered.sum() == 1


def test_cash_transfers_fisher_table(sandbox):
    w = ["year,state,incumbent,scheme,in_force_before_poll,first_paid,months_before_poll,amount_note,kind,challenger_outbid,confidence,source_note"]
    a = ["key,year,state,winner,winner_seats,total_seats,incumbent_returned"]
    # scheme: 3 returned of 4; no scheme: 1 returned of 4
    for i, (sch, ret, inc) in enumerate([(1, "yes", "BJP"), (1, "yes", "INC"), (1, "yes", "BJP"), (1, "no", "INC"),
                                         (0, "yes", "BJP"), (0, "no", "INC"), (0, "no", "TMC"), (0, "no", "BJP")]):
        st = f"S{i}"
        w.append(f"2020,{st},{inc},{'X' if sch else ''},{sch},,{6 if sch else ''},,,no,high,")
        a.append(f"2020 {st},2020,{st},{inc},10,20,{ret}")
    sandbox.copy("analysis/cash_transfers.py")
    sandbox.write("data/welfare/women_cash_transfers.csv", "\n".join(w) + "\n")
    sandbox.write("dashboard/data/assembly.csv", "\n".join(a) + "\n")
    out = sandbox.run("analysis/cash_transfers.py").stdout
    assert "scheme in force                       returned  3/ 4" in out
    assert "no scheme                             returned  1/ 4" in out
    assert "odds ratio 9.00" in out


def _ac(rows):
    cols = "ac_no,ac_name,reserved,winner_party,winner_votes,winner_pct,runner_party,runner_votes,runner_pct,margin"
    return cols + "\n" + "\n".join(",".join(map(str, r)) for r in rows) + "\n"


def test_up_model_scores_claim_and_break_even(sandbox):
    BJP, SP, INC = "Bharatiya Janata Party", "Samajwadi Party", "Indian National Congress"
    r17, r22, r24 = [], [], []
    for i in range(1, 404):
        # 2017: NDA loses seats 1-100; 2022: BJP wins back 1-30 of them
        w17 = (SP, BJP) if i <= 100 else (BJP, SP)
        w22 = (BJP, SP) if i <= 30 or i > 100 else (SP, BJP)
        r17.append([i, f"AC{i}", "", w17[0], 1000, "", w17[1], 900, "", 100])
        r22.append([i, f"AC{i}", "", w22[0], 1000, 45.0, w22[1], 900, 40.0, 100])
        # 2024: NDA leads by +3 pp in seats 1-150, trails by 3 pp elsewhere -> 150 seats at zero swing
        lead = (BJP, SP) if i <= 150 else (SP, BJP)
        r24.append([i, f"AC{i}", "", lead[0], 1000, 46.0, lead[1], 900, 43.0, 100])
    sandbox.copy("analysis/up_model.py")
    for name, rows in [("ac2017", r17), ("ac2022", r22), ("ls2024_segments", r24)]:
        sandbox.write(f"data/up/{name}.csv", _ac(rows))
    out = sandbox.run("analysis/up_model.py").stdout
    assert "Seats the 2017 NDA (BJP+AD(S)+SBSP) did not win: 100" in out
    assert "BJP won 30 of them in 2022 (30%)" in out
    assert "Verdict: MISS" in out
    # at zero swing 150 seats; every trailing seat flips at +3.1 pp (strictly > 0 needed)
    curve = pd.read_csv(sandbox.root / "research/results/up_swing_curve.csv").set_index("swing_pp").nda_seats
    assert curve.loc[0.0] == 150
    assert curve.loc[3.1] == 403
    assert "Break-even: the NDA needs a uniform swing of +3.1 pp" in out


def test_score_forecasts_brier(sandbox):
    sandbox.copy("tools/score_forecasts.py")
    f = ["id,made_on,forecaster,question,p,resolution_rule,resolves_by,outcome,resolved_on,source,notes",
         "a,2026-01-01,me,Q a,0.8,rule,2026-02-01,1,2026-02-01,x,",
         "b,2026-01-01,me,Q b,0.3,rule,2026-02-01,1,2026-02-01,x,",
         "c,2026-01-01,me,Q c,0.6,rule,2030-01-01,,,x,"]
    for sc, p in [("scenario-x", 0.5), ("scenario-y", 0.5)]:
        f.append(f"{sc},2026-01-01,me,{sc},{p},rule,2030-01-01,,,x,")
    sandbox.write("knowledge/forecasts.csv", "\n".join(f) + "\n")
    sandbox.write("knowledge/predictions.csv", "date,channel,video_id,claim,horizon,check_by,status,evidence\n2025-01-01,Chan X,v1,c,1m,2025-02-01,hit,e\n")
    sandbox.write("data/exit_polls/exit_polls_2024_2026.csv", "election,total_seats,majority,pollster,alliance,proj_low,proj_high,actual\n")
    sandbox.write("dashboard/data/assembly.csv", "key,year,state,winner,winner_seats,total_seats,incumbent_returned\n2020 S,2020,S,X,1,2,yes\n")
    out = sandbox.run("tools/score_forecasts.py", "--today", "2026-06-01").stdout
    # Brier: (0.8-1)^2 = 0.04, (0.3-1)^2 = 0.49 -> mean 0.265
    assert "mean Brier 0.265" in out
    assert "resolved 2, open 3" in out


def test_huntington_hill_matches_known_apportionment():
    import math, heapq  # noqa: F401  (the function below is the same one analysis/delimitation.py uses)
    src = (__import__("pathlib").Path(__file__).resolve().parents[1] / "analysis/delimitation.py").read_text()
    ns = {}
    exec(src[src.index("def huntington_hill"):src.index('df["bill"]')], {"math": math, "heapq": heapq}, ns)
    hh = ns["huntington_hill"]
    # textbook example: populations 10, 20, 70 into 10 seats -> 1, 2, 7
    assert hh([10, 20, 70], 10) == [1, 2, 7]
    seats = hh([5, 1, 1, 1], 8)
    assert sum(seats) == 8 and min(seats) == 1
    assert np.argmax(seats) == 0

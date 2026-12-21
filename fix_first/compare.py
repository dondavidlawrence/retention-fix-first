"""Rule vs model: which route groups should operations look at next?

Each row is one route group at the start of a four-week period, described by its
last eight weeks. The answer key is whether the group then lost an unusually high
share of its drivers over the next eight weeks. Groups under MIN_GROUP drivers are
left out, as they are everywhere else.

The model is trained on one simulated batch of terminals and graded on a later,
separate batch it never saw. Both methods get the same number of flags each period.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier

from .analyze import MIN_GROUP
from .simulate import ISSUE_LABELS, random_terminals, simulate

LOOKBACK, AHEAD = 8, 8
PERIODS = list(range(LOOKBACK, 52 - AHEAD + 1, 4))
FEATURES = [
    "drivers", "on_time_share", "late3_or_missed_share", "pay_corrections_per_100",
    "miles_swing", "wait_hours", "new_driver_share", "left_per_100_last8",
]
RULE_ON_TIME = 0.70        # flag when fewer than 70% of home times landed on the promised day
RULE_PAY = 8.0             # or 8+ pay corrections per 100 paychecks
TRAIN_SEED, LATER_SEED, N_TERMINALS = 101, 202, 60


def group_periods(weekly: pd.DataFrame, specs) -> pd.DataFrame:
    spec_by = {(s.terminal, s.group): s for s in specs}
    w = weekly.sort_values(["driver_id", "week"]).copy()
    prev = w.groupby("driver_id")["miles"].shift(1)
    w["chg"] = (w["miles"] - prev).abs() / prev.clip(lower=1)
    w["late_bad"] = w["home_outcome"].isin(["late_3_plus", "missed"])
    rows = []
    for (term, grp), g in w.groupby(["terminal", "group"]):
        per_week = g.groupby("week")["driver_id"].nunique()
        for s in PERIODS:
            past = g[(g["week"] >= s - LOOKBACK) & (g["week"] < s)]
            ahead = g[(g["week"] >= s) & (g["week"] < s + AHEAD)]
            seats = float(per_week.loc[s - LOOKBACK:s - 1].mean())
            if seats < MIN_GROUP:
                continue
            due = past[past["home_due"]]
            rows.append({
                "terminal": term, "group": grp, "period_start": s,
                "drivers": round(seats, 1),
                "on_time_share": (due["home_outcome"] == "on_time").mean() if len(due) else np.nan,
                "late3_or_missed_share": due["late_bad"].mean() if len(due) else np.nan,
                "pay_corrections_per_100": 100 * past["pay_correction"].mean(),
                "miles_swing": past["chg"].mean(),
                "wait_hours": past["dispatch_wait_h"].mean(),
                "new_driver_share": (past.groupby("driver_id")["tenure_weeks"].max() < 13).mean(),
                "left_per_100_last8": 100 * past["left"].sum() / seats,
                "left_per_100_next8": 100 * ahead["left"].sum() / seats,
                "main_issue": spec_by[(term, grp)].main_issue(s - LOOKBACK, s + AHEAD - 1),
            })
    return pd.DataFrame(rows)


def rule_flags(df: pd.DataFrame) -> np.ndarray:
    home = df["on_time_share"].fillna(1.0) < RULE_ON_TIME
    pay = df["pay_corrections_per_100"] >= RULE_PAY
    return (home | pay).astype(int).to_numpy()


def top_n(df: pd.DataFrame, score: str, n_by_period: pd.Series) -> np.ndarray:
    flags = pd.Series(0, index=df.index)
    for s, part in df.groupby("period_start"):
        n = int(n_by_period.get(s, 0))
        flags[part[score].sort_values(ascending=False, kind="stable").index[:n]] = 1
    return flags.to_numpy()


@dataclass
class Comparison:
    train: pd.DataFrame
    later: pd.DataFrame
    high_mark: float
    summary: pd.DataFrame
    misses: pd.DataFrame
    false_flags: pd.DataFrame
    model: object


def _batch(seed: int, prefix: str, n: int) -> tuple[pd.DataFrame, list]:
    specs = random_terminals(n, np.random.default_rng(seed), prefix)
    return group_periods(simulate(specs, seed=seed), specs), specs


def run_comparison(n_terminals: int = N_TERMINALS) -> Comparison:
    train, _ = _batch(TRAIN_SEED, "T", n_terminals)
    later, _ = _batch(LATER_SEED, "L", n_terminals)
    # "High turnover ahead": in the top quarter of the training batch.
    high_mark = float(train["left_per_100_next8"].quantile(0.75))
    for df in (train, later):
        df["high_ahead"] = (df["left_per_100_next8"] >= high_mark).astype(int)

    model = HistGradientBoostingClassifier(max_depth=3, learning_rate=0.06, max_iter=250,
                                           l2_regularization=1.0, min_samples_leaf=30,
                                           random_state=7)
    model.fit(train[FEATURES], train["high_ahead"])
    later["rule_flag"] = rule_flags(later)
    later["model_score"] = model.predict_proba(later[FEATURES])[:, 1].round(3)
    later["model_flag"] = top_n(later, "model_score", later.groupby("period_start")["rule_flag"].sum())
    later["problem the simulation set"] = later["main_issue"].map(ISSUE_LABELS)

    rows = []
    high = later["high_ahead"] == 1
    for name, col in [(f"Rule (home time on the promised day under {RULE_ON_TIME:.0%}, "
                       f"or {RULE_PAY:.0f}+ pay corrections per 100 paychecks)", "rule_flag"),
                      ("Model (same number of flags)", "model_flag")]:
        f = later[col] == 1
        rows.append({
            "method": name,
            "flags": int(f.sum()),
            "high-turnover groups caught": int((f & high).sum()),
            "missed": int((~f & high).sum()),
            "false flags": int((f & ~high).sum()),
            "share caught": f"{(f & high).sum() / high.sum():.0%}",
            "share of flags that were right": f"{(f & high).sum() / f.sum():.0%}",
        })
    summary = pd.DataFrame(rows)

    h = later[high]
    misses = (h.assign(rule_missed=1 - h["rule_flag"], model_missed=1 - h["model_flag"])
              .groupby("problem the simulation set")[["high_ahead", "rule_missed", "model_missed"]].sum()
              .rename(columns={"high_ahead": "high-turnover group-periods", "rule_missed": "rule missed",
                               "model_missed": "model missed"})
              .sort_values("high-turnover group-periods", ascending=False))
    ok = later[~high]
    false_flags = (ok.groupby("problem the simulation set")[["rule_flag", "model_flag"]].sum()
                   .rename(columns={"rule_flag": "rule false flags", "model_flag": "model false flags"})
                   .sort_values("rule false flags", ascending=False))
    return Comparison(train, later, high_mark, summary, misses, false_flags, model)

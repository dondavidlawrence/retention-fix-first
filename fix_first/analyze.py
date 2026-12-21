"""Terminal and route-group views: promised vs actual home time, pay corrections,
week-to-week miles and departures. No driver is ranked or named.

Groups with fewer than MIN_GROUP drivers are left out of every figure, terminal
totals included, so their numbers can't be worked out by subtraction.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .simulate import ISSUE_LABELS

MIN_GROUP = 10            # smallest group shown
HOME_KINDS = ["on_time", "late_1_2", "late_3_plus", "missed"]
HOME_LABELS = {"on_time": "On the promised day", "late_1_2": "1 to 2 days late",
               "late_3_plus": "3 or more days late", "missed": "Missed"}

# A driver-week counts as exposed to a problem when, going into that week:
EXPOSURE_RULES = {
    "home_time": "one of the driver's last 3 promised home times was 3+ days late or missed",
    "pay": "the driver had a paycheck corrected in the last 8 weeks",
    "miles": "the driver's miles swung more than 20% week to week over the last 4 weeks",
    "dispatch": "the driver averaged more than 13 hours a week waiting for a load over the last 3 weeks",
}

NEXT_STEPS = {
    "pay": "Audit pay corrections, starting with {group}.",
    "home_time": "Review dispatch planning and home-time commitments, starting with {group}.",
    "dispatch": "Review dispatch planning and home-time commitments, starting with {group}.",
    "miles": "Review load planning to steady weekly miles, starting with {group}.",
}


def year(weekly: pd.DataFrame) -> pd.DataFrame:
    return weekly[weekly["week"] >= 0]


def group_sizes(weekly: pd.DataFrame) -> pd.DataFrame:
    y = year(weekly)
    return (y.groupby(["terminal", "group", "week"])["driver_id"].nunique()
            .groupby(["terminal", "group"]).mean().rename("drivers").reset_index())


def shown_groups(weekly: pd.DataFrame) -> pd.DataFrame:
    sizes = group_sizes(weekly)
    sizes["shown"] = sizes["drivers"] >= MIN_GROUP
    return sizes


def group_table(weekly: pd.DataFrame, terminal: str) -> pd.DataFrame:
    """One row per shown route group in a terminal."""
    sizes = shown_groups(weekly)
    keep = sizes[(sizes["terminal"] == terminal) & sizes["shown"]]
    y = year(weekly)
    y = y[y["terminal"] == terminal]
    rows = []
    for _, g in keep.iterrows():
        part = y[y["group"] == g["group"]]
        due = part[part["home_due"]]
        mix = due["home_outcome"].value_counts(normalize=True).reindex(HOME_KINDS, fill_value=0)
        swing = _miles_swing(part)
        rows.append({
            "group": g["group"],
            "drivers": int(round(g["drivers"])),
            "left this year": int(part["left"].sum()),
            "turnover %": round(100 * part["left"].sum() / g["drivers"]),
            "promised home times": len(due),
            **{HOME_LABELS[k] + " %": round(100 * mix[k]) for k in HOME_KINDS},
            "avg days late when late": round(float(due.loc[due["days_late"].between(1, 6), "days_late"].mean()), 1),
            "pay corrections per 100 paychecks": round(100 * part["pay_correction"].mean(), 1),
            "week-to-week miles swing %": round(100 * swing, 0),
            "avg hours waiting for a load": round(float(part["dispatch_wait_h"].mean()), 1),
        })
    return pd.DataFrame(rows).sort_values("drivers", ascending=False).reset_index(drop=True)


def hidden_drivers(weekly: pd.DataFrame, terminal: str) -> int:
    sizes = shown_groups(weekly)
    h = sizes[(sizes["terminal"] == terminal) & ~sizes["shown"]]
    return int(round(h["drivers"].sum()))


def _miles_swing(part: pd.DataFrame) -> float:
    p = part.sort_values(["driver_id", "week"])
    prev = p.groupby("driver_id")["miles"].shift(1)
    change = (p["miles"] - prev).abs() / prev.clip(lower=1)
    return float(change.mean())


def exposures(weekly: pd.DataFrame) -> pd.DataFrame:
    """Driver-weeks with what each driver had been through going into that week."""
    w = weekly.sort_values(["driver_id", "week"]).copy()
    by = w.groupby("driver_id", sort=False)

    bad = w["home_outcome"].isin(["late_3_plus", "missed"]).astype(float).where(w["home_due"])
    due_rows = w[w["home_due"]].assign(bad=bad[w["home_due"]])
    bad_last3 = due_rows.groupby("driver_id")["bad"].transform(lambda s: s.rolling(3, min_periods=1).max())
    w["home_time_bad"] = bad_last3.reindex(w.index)
    w["home_time_bad"] = by["home_time_bad"].transform(lambda s: s.ffill().shift(1)).fillna(0)

    w["pay_bad"] = by["pay_correction"].transform(lambda s: s.rolling(8, min_periods=1).sum().shift(1)).fillna(0) >= 1
    prev = by["miles"].shift(1)
    w["_chg"] = (w["miles"] - prev).abs() / prev.clip(lower=1)
    w["miles_bad"] = by["_chg"].transform(lambda s: s.rolling(4, min_periods=2).mean().shift(1)).fillna(0) > 0.20
    w["dispatch_bad"] = by["dispatch_wait_h"].transform(lambda s: s.rolling(3, min_periods=1).mean().shift(1)).fillna(0) > 13
    w["home_time_bad"] = w["home_time_bad"] >= 1
    return w.drop(columns="_chg")


@dataclass
class FixFirst:
    terminal: str
    issue: str
    group: str
    next_step: str
    evidence: pd.DataFrame   # one row per issue


def fix_first(weekly: pd.DataFrame, terminal: str) -> FixFirst:
    """Which problem lines up with the most departures beyond what drivers without it
    show, in the shown groups of one terminal. A link, not proof of cause."""
    sizes = shown_groups(weekly)
    groups = sizes[(sizes["terminal"] == terminal) & sizes["shown"]]["group"]
    w = exposures(weekly[(weekly["terminal"] == terminal) & weekly["group"].isin(groups)])
    w = year(w)
    rows = []
    for issue in ["home_time", "pay", "miles", "dispatch"]:
        col = f"{issue}_bad"
        e = w[w[col]]
        # Compare against drivers in the same route groups without the problem, so a
        # group that has several problems at once isn't double-counted.
        expected = 0.0
        for g, part in w.groupby("group"):
            n_e = int(part[col].sum())
            if n_e:
                expected += n_e * part.loc[~part[col], "left"].mean()
        n_e = len(e)
        rate_e = e["left"].mean() if n_e else 0.0
        rate_u = expected / n_e if n_e else w.loc[~w[col], "left"].mean()
        extra = max(0.0, e["left"].sum() - expected) if n_e else 0.0
        share = w.groupby("group")[col].mean()
        rows.append({
            "issue": issue,
            "problem": ISSUE_LABELS[issue],
            "driver-weeks with it": n_e,
            "share of driver-weeks": round(100 * n_e / len(w)),
            "left per 100 driver-months, with it": round(400 * rate_e, 1),
            "left per 100 driver-months, same groups without it": round(400 * rate_u, 1),
            "departures beyond the without rate": round(extra, 1),
            "group with the most of it": share.idxmax(),
        })
    ev = pd.DataFrame(rows).sort_values("departures beyond the without rate", ascending=False).reset_index(drop=True)
    top = ev.iloc[0]
    step = NEXT_STEPS[top["issue"]].format(group=f"the {top['group with the most of it']} group")
    return FixFirst(terminal, top["issue"], top["group with the most of it"], step, ev)


def turnover(weekly: pd.DataFrame, terminal: str) -> dict:
    t = group_table(weekly, terminal)
    drivers = t["drivers"].sum()
    left = t["left this year"].sum()
    return {"drivers": int(drivers), "left": int(left), "turnover %": round(100 * left / drivers)}

"""Simulated terminals, route groups and drivers, week by week.

Everything here is made up: the terminals, the drivers and every setting below.
The settings are simulation choices, not industry figures. They decide what makes
drivers leave in this fake fleet, so the demo can check whether the analysis finds
those patterns from the weekly data alone.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

WEEKS = 52           # the simulated year runs from week 0 to week 51
WARM_UP = 12         # weeks simulated before week 0 so the year starts mid-stream
ISSUES = ("home_time", "pay", "miles", "dispatch")

ISSUE_LABELS = {
    "home_time": "Home time not kept as promised",
    "pay": "Paychecks needing corrections",
    "miles": "Miles swinging week to week",
    "dispatch": "Long waits for a load",
    "new_driver": "Early weeks with the fleet",
    "outside": "Outside reasons (not in the data)",
    "none": "No problem set (chance and new drivers)",
}

# Route groups: (promised home time every N weeks, usual weekly miles). Simulation settings.
ROUTE_GROUPS = {
    "Regional": (1, 2300),
    "Dedicated": (1, 2100),
    "Over the road": (3, 2700),
    "Local": (1, 1500),
}

BASE_LOGIT = -6.3          # weekly odds of leaving with nothing going wrong
OUTSIDE_WEEKLY = 0.002     # leaving for reasons the data can't show (family, an outside offer)
HOME_POINTS = {"on_time": 0.0, "late_1_2": 0.3, "late_3_plus": 1.0, "missed": 1.3}


@dataclass
class Stretch:
    """A stretch of weeks when one problem is worse in a route group. Hidden from the analysis."""
    issue: str
    start: int
    end: int
    strength: float   # 0 to 1


@dataclass
class GroupSpec:
    terminal: str
    group: str
    seats: int
    stretches: list[Stretch] = field(default_factory=list)
    background: dict = field(default_factory=dict)   # mild year-round level per issue, 0 to 1

    def level(self, issue: str, week: int) -> float:
        lv = self.background.get(issue, 0.0)
        for s in self.stretches:
            if s.issue == issue and s.start <= week <= s.end:
                lv = max(lv, s.strength)
        return lv

    def main_issue(self, start: int, end: int) -> str:
        """The strongest problem set for weeks start..end, for grading only."""
        best, best_lv = "none", 0.25
        for issue in ISSUES:
            lv = max(self.level(issue, w) for w in range(start, end + 1))
            if lv > best_lv:
                best, best_lv = issue, lv
        return best


def home_outcome(rng: np.random.Generator, s: float) -> tuple[str, int]:
    """What happened to one promised home time, given the home-time problem level s."""
    p = np.array([0.86 - 0.58 * s, 0.09 + 0.22 * s, 0.03 + 0.20 * s, 0.02 + 0.16 * s])
    kind = ["on_time", "late_1_2", "late_3_plus", "missed"][rng.choice(4, p=p / p.sum())]
    days = {"on_time": 0, "late_1_2": int(rng.integers(1, 3)), "late_3_plus": int(rng.integers(3, 6)),
            "missed": 7}[kind]
    return kind, days


def leave_pressure(tenure: int, home_points: float, corrections_8w: int, swing_4w: float,
                   wait_3w: float) -> dict[str, float]:
    """How much each cause adds to a driver's weekly odds of leaving (log-odds)."""
    return {
        "new_driver": 1.6 * np.exp(-tenure / 7),
        "home_time": 0.9 * min(home_points, 3.0),
        "pay": 0.8 * min(corrections_8w, 3),
        "miles": 6.0 * max(0.0, swing_4w - 0.12),
        "dispatch": 0.12 * max(0.0, wait_3w - 11.0),
    }


ROW_COLUMNS = ["terminal", "group", "driver_id", "week", "tenure_weeks", "home_due",
               "home_outcome", "days_late", "miles", "pay_correction", "dispatch_wait_h",
               "left", "left_reason"]


def simulate_group(spec: GroupSpec, rng: np.random.Generator) -> list[tuple]:
    home_every, usual = ROUTE_GROUPS[spec.group]
    rows: list[tuple] = []
    for seat in range(spec.seats):
        tenure = -int(min(rng.exponential(90), 400))   # weeks on board at the start of warm-up
        start = -WARM_UP
        n = 0
        while start < WEEKS:
            driver_id = f"{spec.terminal}-{spec.group[:3].upper()}-{seat:02d}-{n}"
            start = _simulate_driver(spec, driver_id, start, -tenure, home_every, usual, rng, rows)
            tenure, n = 0, n + 1      # the seat is filled by a new hire
    return rows


def _simulate_driver(spec, driver_id, start, tenure0, home_every, usual, rng, rows) -> int:
    """Simulate one driver from `start`; return the week a replacement starts (or WEEKS)."""
    tolerance = rng.normal(0, 0.4)
    offset = int(rng.integers(home_every))
    points: list[float] = []
    corrections: list[int] = []
    miles_hist: list[float] = []
    waits: list[float] = []
    for t in range(start, WEEKS):
        tenure = tenure0 + (t - start)
        home_due = (t + offset) % home_every == 0 and tenure >= 2
        outcome, days = "", 0
        if home_due:
            outcome, days = home_outcome(rng, spec.level("home_time", t))
            points.append(HOME_POINTS[outcome])
        sd = 0.07 + 0.25 * spec.level("miles", t)
        miles = max(0.0, usual * rng.normal(1.0, sd))
        correction = int(rng.random() < 0.02 + 0.20 * spec.level("pay", t))
        wait = rng.gamma(4.0, 1.75) + 12.0 * spec.level("dispatch", t) * rng.uniform(0.7, 1.3)
        corrections.append(correction)
        waits.append(wait)
        miles_hist.append(miles)
        recent = np.array(miles_hist[-5:])
        swing = float(np.mean(np.abs(np.diff(recent)) / np.maximum(recent[:-1], 1))) if len(recent) > 1 else 0.0
        pressure = leave_pressure(tenure, sum(points[-3:]), sum(corrections[-8:]), swing,
                                  float(np.mean(waits[-3:])))
        left, reason = False, ""
        if rng.random() < OUTSIDE_WEEKLY:
            left, reason = True, "outside"
        elif rng.random() < 1 / (1 + np.exp(-(BASE_LOGIT + tolerance + sum(pressure.values())))):
            top = max(pressure, key=pressure.get)
            left, reason = True, (top if pressure[top] >= 0.3 else "outside")
        rows.append((spec.terminal, spec.group, driver_id, t, tenure, home_due, outcome, days,
                     round(miles), correction, round(wait, 1), left, reason))
        if left:
            return t + 1 + int(rng.integers(0, 3))
    return WEEKS


def simulate(specs: list[GroupSpec], seed: int) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rows: list[tuple] = []
    for spec in specs:
        rows.extend(simulate_group(spec, rng))
    return pd.DataFrame(rows, columns=ROW_COLUMNS)


def featured_terminals() -> list[GroupSpec]:
    """Two fictional terminals with similar turnover and different problems.

    North: home time mostly kept, but paychecks in the Dedicated group keep needing
    corrections, and Regional has a milder version of the same problem.
    South: pay is clean, but Over-the-road home time keeps slipping while drivers wait
    longer for loads, and Regional home time slips for part of the year.
    Each terminal also has a Local group too small to show.
    """
    return [
        GroupSpec("North", "Regional", 28, background={"pay": 0.25, "home_time": 0.05}),
        GroupSpec("North", "Dedicated", 34, [Stretch("pay", -12, 51, 0.75)],
                  background={"home_time": 0.05}),
        GroupSpec("North", "Over the road", 22, background={"home_time": 0.1, "miles": 0.1}),
        GroupSpec("North", "Local", 6),
        GroupSpec("South", "Regional", 30, [Stretch("home_time", 18, 40, 0.55)]),
        GroupSpec("South", "Dedicated", 26, background={"home_time": 0.05}),
        GroupSpec("South", "Over the road", 32,
                  [Stretch("home_time", -12, 51, 0.6), Stretch("dispatch", 8, 51, 0.5)]),
        GroupSpec("South", "Local", 7),
    ]


def random_terminals(n: int, rng: np.random.Generator, prefix: str) -> list[GroupSpec]:
    """A batch of random fictional terminals for the rule-vs-model comparison."""
    specs = []
    for i in range(n):
        name = f"{prefix}{i:03d}"
        groups = rng.choice(list(ROUTE_GROUPS), size=int(rng.integers(3, 5)), replace=False)
        for g in groups:
            seats = int(rng.integers(5, 41))
            background = {iss: float(rng.uniform(0, 0.2)) for iss in ISSUES}
            stretches = []
            for iss in ISSUES:
                if rng.random() < 0.35:
                    st = int(rng.integers(-WARM_UP, 41))
                    stretches.append(Stretch(iss, st, st + int(rng.integers(8, 31)),
                                             float(rng.uniform(0.4, 1.0))))
            specs.append(GroupSpec(name, str(g), seats, stretches, background))
    return specs

"""docs/results.md: the full tables behind the README."""

from __future__ import annotations

from .analyze import MIN_GROUP, fix_first, group_table, hidden_drivers, turnover
from .compare import AHEAD, LOOKBACK, Comparison


def _md(df, index=False) -> str:
    return df.to_markdown(index=index)


def write_report(weekly, comp: Comparison, seed: int) -> str:
    out = ["# Results", "",
           f"Simulated data only (featured terminals: seed {seed}; comparison batches: seeds 101 and 202). "
           f"Groups with fewer than {MIN_GROUP} drivers are left out of every figure.", ""]
    for term in ("North", "South"):
        tv = turnover(weekly, term)
        ff = fix_first(weekly, term)
        out += [f"## {term} terminal", "",
                f"{tv['drivers']} drivers (average seats) in the groups shown, {tv['left']} left this year "
                f"({tv['turnover %']}% turnover). {hidden_drivers(weekly, term)} drivers in a group too small "
                "to show are left out.", "",
                f"**Fix first:** {ff.next_step}", "",
                _md(group_table(weekly, term)), "",
                "What lines up with drivers leaving (per 100 driver-months):", "",
                _md(ff.evidence.drop(columns="issue")), ""]
    later = comp.later
    out += ["## Rule vs model on a later batch", "",
            f"Each row is a route group at the start of a four-week period, described by its last "
            f"{LOOKBACK} weeks. \"High turnover ahead\" means the group lost at least "
            f"{comp.high_mark:.1f} drivers per 100 seats over the next {AHEAD} weeks, the top quarter of "
            f"the training batch. The model trained on {comp.train['terminal'].nunique()} simulated "
            f"terminals and was graded on {later['terminal'].nunique()} different ones "
            f"({len(later)} group-periods, {int(later['high_ahead'].sum())} with high turnover ahead).", "",
            _md(comp.summary), "",
            "High-turnover group-periods each method missed, by the problem the simulation set:", "",
            _md(comp.misses, index=True), "",
            "False flags (flagged, but turnover stayed under the mark), by the problem the simulation set:", "",
            _md(comp.false_flags, index=True), "",
            "Many of the rule's false flags are groups with a real home-time or pay problem whose drivers "
            "hadn't started leaving yet. That's a flag worth having even though it counts as false here.", ""]
    return "\n".join(out)

"""Run the Fix First demo: python -m fix_first [--out DIR] [--seed S] [--terminals N]"""

from __future__ import annotations

import argparse
from pathlib import Path

from .analyze import fix_first, group_table, turnover
from .charts import fix_first_chart, home_time_chart, misses_chart
from .compare import run_comparison
from .page import build_page
from .report import write_report
from .simulate import featured_terminals, simulate

FEATURED_SEED = 6


def main() -> None:
    ap = argparse.ArgumentParser(description="Driver retention by terminal and route group, on simulated data.")
    ap.add_argument("--out", default="output", help="folder for the page, tables, report and charts")
    ap.add_argument("--seed", type=int, default=FEATURED_SEED, help="random seed for the two featured terminals")
    ap.add_argument("--terminals", type=int, default=60, help="simulated terminals per comparison batch")
    args = ap.parse_args()

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    weekly = simulate(featured_terminals(), seed=args.seed)
    comp = run_comparison(args.terminals)

    for term in ("North", "South"):
        tv, ff = turnover(weekly, term), fix_first(weekly, term)
        print(f"{term} terminal: {tv['drivers']} drivers, {tv['left']} left ({tv['turnover %']}%). "
              f"Fix first: {ff.next_step}")
        group_table(weekly, term).to_csv(out / f"{term.lower()}-groups.csv", index=False)
    print()
    print(comp.summary.to_string(index=False))

    (out / "index.html").write_text(build_page(weekly, comp))
    (out / "results.md").write_text(write_report(weekly, comp, args.seed))
    home_time_chart(weekly, out / "home-time-promised-vs-actual.png")
    fix_first_chart(weekly, out / "fix-first-by-terminal.png")
    misses_chart(comp, out / "rule-vs-model-misses.png")
    print(f"\nWrote index.html, results.md, two group tables and three charts to {out}/")


if __name__ == "__main__":
    main()

# Fix First

**[Try the demo](https://donalddlawrence.com/fix-first-demo.html)** — Compare fictional terminal and route-group retention patterns to identify operational issues worth investigating.

![Fix First demo screenshot: fictional South terminal shows turnover and route-group home-time issues.](docs/live-demo-screenshot-2026-12-22.jpg)

*Live demo screenshot: simulated terminal and route-group data, not individual driver predictions or evidence of causation.*

Two terminals lose drivers at about the same rate for different reasons. This demo shows an operations manager which problem to fix first at each one, using route-group numbers, never a list of drivers.

```
$ python -m fix_first
North terminal: 83 drivers, 45 left (54%). Fix first: Audit pay corrections, starting with the Dedicated group.
South terminal: 87 drivers, 46 left (53%). Fix first: Review dispatch planning and home-time commitments, starting with the Over the road group.
```

> **Simulated data only, and no driver is ranked.** Every terminal, route group and number in this repo is made up by `fix_first/simulate.py`. Nothing comes from any carrier. Everything is reported by terminal and route group, and groups with fewer than 10 drivers are left out of every figure, terminal totals included, so their numbers can't be worked out by subtraction.

**Try it:** open [`docs/index.html`](docs/index.html) in a browser (or on GitHub Pages) and switch between the North and South terminals.

## Why I built it

When I ran my own fleet, I handled owner-operator recruiting and retention. A turnover number tells you that drivers are leaving. It doesn't tell you what to fix on Monday morning.

One way to attack turnover is a list of drivers "likely to quit." I think that's the wrong question for an operations leader. A name on a list invites the wrong conversation, and it doesn't fix the reason the driver is unhappy. The better question is which promise the operation keeps breaking, where, and how many departures line up with it.

## Promised vs actual home time

Home time comes first because it's a promise the operation makes to every driver, and it's easy to check whether it was kept. Every promised home time this year, by what actually happened:

![Promised vs actual home time by route group, North and South terminals](docs/home-time-promised-vs-actual.png)

At North, home time is mostly kept in every group. At South, the Over-the-road group got home on the promised day only 52% of the time, and 12% of its promised home times were missed outright.

## Same turnover, different first fix

For each problem, the demo compares drivers who had it going into a week with drivers in the **same route groups** who didn't, and counts the departures beyond that baseline:

![Departures linked to each problem, by terminal](docs/fix-first-by-terminal.png)

- **North (54% turnover): audit pay corrections, starting with Dedicated.** Dedicated drivers needed a pay correction on 16.5 of every 100 paychecks. Drivers with a recent correction left at 5.7 per 100 driver-months, against 2.5 in the same groups without one.
- **South (53% turnover): review dispatch planning and home-time commitments, starting with Over the road.** Drivers whose recent home time was 3+ days late or missed left at 5.8 per 100 driver-months, against 3.5 in the same groups. Pay corrections are a close second at South, which is worth knowing before anyone declares victory.
- **Small groups stay hidden.** Each terminal has a Local group of 6 or 7 drivers. With groups that small, a percentage points at individual people, so the page leaves them out and says so.

This is a link in the data, not proof of cause. In a real fleet I'd check it with the drivers and exit interviews before spending money on it.

## Rule vs model, on a later batch

Could a model tell operations which route groups to look at next month? I compared it with a simple rule a manager could run from a spreadsheet: flag a group when fewer than 70% of its home times landed on the promised day, or it had 8+ pay corrections per 100 paychecks.

The model was trained on one batch of 60 simulated terminals and graded on a later batch of 60 different terminals it never saw. Both methods got the same number of flags each period. "High turnover ahead" means a group lost at least 13.6 drivers per 100 seats over the next 8 weeks.

| Method | Flags | High-turnover groups caught | Missed | False flags |
|---|---|---|---|---|
| Rule | 478 | 192 of 410 (47%) | 218 | 286 |
| Model | 478 | 217 of 410 (53%) | 193 | 261 |

![What each method missed, by the problem the simulation set](docs/rule-vs-model-misses.png)

- **The model's edge is small, and it comes from one place.** The rule only watches home time and pay, so it missed 76 of 108 groups whose problem was miles swinging week to week. The model caught most of those.
- **The rule is better at what it watches.** It missed 24 home-time groups and 16 pay groups. The model missed 41 and 31.
- **Many of the rule's "false flags" aren't wrong.** 122 were groups with a real home-time problem and 106 with a real pay problem whose drivers hadn't started leaving yet. An operations manager would want those flags.
- **Nobody catches chance.** 79 high-turnover periods came from no problem at all, just new hires and outside reasons. Both methods missed almost all of them, as they should.

The honest takeaway: a model can widen what a manager watches, but a clear rule on the right two promises does most of the work, and neither one predicts who will quit.

Full tables: [docs/results.md](docs/results.md).

## How it works

1. **Simulated terminals (`simulate.py`).** Each terminal has route groups (Regional, Dedicated, Over the road, Local), each with a home-time promise and usual weekly miles. Week by week, every driver gets a promised home time (on the day, 1 to 2 days late, 3+ days late, or missed), a paycheck that may need a correction, their miles and their hours waiting for a load. Problems switch on and off by group, and a driver's odds of leaving rise with what they've been through. When a driver leaves, a new hire fills the seat. The settings are mine, not industry figures.
2. **Group views (`analyze.py`).** Promised vs actual home time, pay corrections per 100 paychecks, week-to-week miles swing, waits for a load and turnover, by route group. Groups under 10 drivers are dropped before anything is added up.
3. **Fix first (`analyze.py`).** For each problem, departures among drivers who had it, minus what drivers in the same groups without it would predict. The biggest gap is the first fix, and the group with the most of it is where to start.
4. **Rule vs model (`compare.py`).** Route-group snapshots every four weeks, described by their last 8 weeks. A gradient-boosted tree model (scikit-learn) is trained on one batch and graded on a later, separate batch against the rule, at the same workload.
5. **The page (`page.py`).** One static HTML file with the numbers built in. No server, no tracking, no outside scripts.

## Run it

Python 3.10 or later.

```bash
pip install -r requirements.txt
python -m fix_first --out output      # page, results.md, group tables and three charts
python -m unittest -v                 # 13 checks
```

## What it doesn't do

- **It doesn't rank or name drivers.** There is no per-driver score anywhere in the output.
- **It doesn't prove cause.** It shows which problems line up with departures. The drivers confirm why.
- **It doesn't use personal traits.** Age, gender, race and anything like them aren't simulated and aren't used.
- **Its numbers aren't benchmarks.** Turnover rates, thresholds and problem sizes are simulation settings. On real data, the same method would need a year of home-time, payroll and dispatch records by route group.

## Project layout

```
fix_first/
  simulate.py   simulated terminals, route groups and drivers, week by week
  analyze.py    group views, small-group hiding, fix-first evidence
  compare.py    rule vs model on a later simulated batch
  page.py       docs/index.html with the terminal switch
  report.py     docs/results.md
  charts.py     the three charts
tests/          13 checks, including that small groups stay hidden and no driver is named
docs/           the sample run
```

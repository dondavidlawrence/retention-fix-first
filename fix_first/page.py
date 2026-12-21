"""A single static page (docs/index.html) that lets a visitor switch between the two
terminals. No server, no tracking, no outside scripts: it works on GitHub Pages or
opened straight from disk."""

from __future__ import annotations

import json

from .analyze import HOME_KINDS, HOME_LABELS, MIN_GROUP, fix_first, group_table, hidden_drivers, turnover
from .compare import Comparison

WHY = {
    "pay": "Drivers who had a paycheck corrected in the last eight weeks left more often than drivers "
           "in the same groups whose pay was right, and it adds up to more departures here than any "
           "other problem.",
    "home_time": "Drivers whose last home times were three or more days late, or missed, left more often "
                 "than drivers in the same groups whose home time was kept, and it adds up to more "
                 "departures here than any other problem.",
    "dispatch": "Drivers waiting more than 13 hours a week for a load left more often than drivers in the "
                "same groups who weren't, and it adds up to more departures here than any other problem.",
    "miles": "Drivers whose miles swung more than 20% week to week left more often than drivers in the same "
             "groups with steady miles, and it adds up to more departures here than any other problem.",
}


def terminal_data(weekly, terminal: str) -> dict:
    t = group_table(weekly, terminal)
    ff = fix_first(weekly, terminal)
    ev = ff.evidence
    return {
        "name": terminal,
        "kpi": turnover(weekly, terminal),
        "hidden": hidden_drivers(weekly, terminal),
        "groups": [{
            "group": r["group"], "drivers": int(r["drivers"]), "left": int(r["left this year"]),
            "turnover": int(r["turnover %"]), "promises": int(r["promised home times"]),
            "home": [int(r[HOME_LABELS[k] + " %"]) for k in HOME_KINDS],
            "pay": float(r["pay corrections per 100 paychecks"]),
            "swing": int(r["week-to-week miles swing %"]),
            "wait": float(r["avg hours waiting for a load"]),
        } for _, r in t.iterrows()],
        "step": ff.next_step,
        "why": WHY[ff.issue],
        "evidence": [{
            "problem": r["problem"], "share": int(r["share of driver-weeks"]),
            "with": float(r["left per 100 driver-months, with it"]),
            "without": float(r["left per 100 driver-months, same groups without it"]),
            "extra": float(r["departures beyond the without rate"]),
        } for _, r in ev.iterrows()],
    }


def build_page(weekly, comp: Comparison) -> str:
    s = comp.summary
    data = {
        "terminals": [terminal_data(weekly, "North"), terminal_data(weekly, "South")],
        "homeLabels": [HOME_LABELS[k] for k in HOME_KINDS],
        "minGroup": MIN_GROUP,
        "compare": [{"method": r["method"], "flags": int(r["flags"]),
                     "caught": int(r["high-turnover groups caught"]), "missed": int(r["missed"]),
                     "false": int(r["false flags"])} for _, r in s.iterrows()],
    }
    blob = json.dumps(data).replace("</", "<\\/")
    return TEMPLATE.replace("__DATA__", blob)


TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Fix First: driver retention by terminal (simulated data)</title>
<style>
  :root { --ink:#191919; --muted:#5f5f5f; --line:#e3e3e3; --panel:#f6f7f9; --blue:#257de0;
          --late:#9cc4f0; --late3:#f4a261; --missed:#d1495b; --orange:#f47230; }
  * { box-sizing: border-box; }
  body { margin:0; font:15px/1.5 -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; color:var(--ink); background:#fff; }
  main { max-width: 960px; margin: 0 auto; padding: 28px 20px 48px; }
  h1 { font-size: 26px; margin: 0 0 6px; }
  h2 { font-size: 18px; margin: 32px 0 6px; }
  p { margin: 6px 0; }
  .muted { color: var(--muted); }
  .note { background: var(--panel); border-radius: 8px; padding: 10px 14px; font-size: 14px; margin: 14px 0; }
  .switch { display:flex; gap:8px; margin: 22px 0 8px; }
  .switch button { font: inherit; padding: 8px 16px; border-radius: 999px; border: 1px solid var(--line); background:#fff; cursor:pointer; }
  .switch button[aria-pressed="true"] { background: var(--ink); color:#fff; border-color: var(--ink); }
  .kpis { display:grid; grid-template-columns: repeat(3, 1fr); gap: 12px; margin: 14px 0; }
  .kpi { background: var(--panel); border-radius: 8px; padding: 12px 14px; }
  .kpi b { display:block; font-size: 26px; }
  .step { border: 2px solid var(--orange); border-radius: 10px; padding: 14px 16px; margin: 16px 0; }
  .step h3 { margin: 0 0 4px; font-size: 13px; text-transform: uppercase; letter-spacing: .04em; color: var(--orange); }
  .step p.big { font-size: 18px; font-weight: 600; margin: 0 0 6px; }
  .bars { margin: 10px 0; }
  .bar-row { display:grid; grid-template-columns: 210px 1fr 80px; align-items:center; gap: 10px; margin: 8px 0; }
  .bar { display:flex; height: 22px; border-radius: 4px; overflow:hidden; background: var(--line); }
  .bar span { display:block; height:100%; }
  .legend { display:flex; flex-wrap:wrap; gap: 14px; font-size: 13px; color: var(--muted); }
  .legend i { display:inline-block; width:12px; height:12px; border-radius:2px; margin-right:5px; vertical-align:-1px; }
  table { border-collapse: collapse; width: 100%; font-size: 14px; margin: 8px 0; }
  th, td { text-align: left; padding: 7px 8px; border-bottom: 1px solid var(--line); vertical-align: top; }
  th { color: var(--muted); font-weight: 600; font-size: 13px; }
  td.num, th.num { text-align: right; }
  .wrap { overflow-x: auto; }
  footer { margin-top: 36px; font-size: 13px; color: var(--muted); }
  @media (max-width: 640px) { .bar-row { grid-template-columns: 1fr; gap: 4px; } .kpis { grid-template-columns: 1fr; } }
</style>
</head>
<body>
<main>
  <h1>Fix First</h1>
  <p>Two terminals lose drivers at about the same rate. The reasons are different, so the first fix should be too.</p>
  <div class="note"><b>Simulated data only.</b> Every terminal, group and number on this page is made up. No driver is ranked or named: everything is by route group, and groups with fewer than <span id="min"></span> drivers are left out of every figure, totals included.</div>

  <div class="switch" role="group" aria-label="Choose a terminal">
    <button type="button" data-i="0" aria-pressed="true">North terminal</button>
    <button type="button" data-i="1" aria-pressed="false">South terminal</button>
  </div>

  <div class="kpis">
    <div class="kpi"><span class="muted">Drivers (average seats)</span><b id="k-drivers"></b></div>
    <div class="kpi"><span class="muted">Left this year</span><b id="k-left"></b></div>
    <div class="kpi"><span class="muted">Turnover</span><b id="k-turn"></b></div>
  </div>
  <p class="muted" id="hidden"></p>

  <div class="step">
    <h3>Fix first</h3>
    <p class="big" id="step"></p>
    <p id="why"></p>
    <p class="muted">A link in the data isn't proof of cause. Before acting, check it with the drivers and with exit interviews.</p>
  </div>

  <h2>Promised vs actual home time</h2>
  <p class="muted">Every promised home time this year, by what actually happened.</p>
  <div class="legend" id="legend"></div>
  <div class="bars" id="bars"></div>

  <h2>Route groups</h2>
  <div class="wrap"><table id="groups"></table></div>

  <h2>What lines up with drivers leaving</h2>
  <p class="muted">Departures per 100 driver-months, for drivers who had each problem going into a week, compared with drivers in the same route groups who didn't.</p>
  <div class="wrap"><table id="evidence"></table></div>

  <h2>Rule vs model, on a later batch</h2>
  <p class="muted">Which route groups should operations look at next? Both methods got the same number of flags on 60 simulated terminals the model never saw. This shows how each one judges, not a way to predict who will quit.</p>
  <div class="wrap"><table id="compare"></table></div>

  <footer>Built by Donald Lawrence with simulated data. Source and method on GitHub.</footer>
</main>
<script>
const DATA = __DATA__;
const COLORS = ["var(--blue)", "var(--late)", "var(--late3)", "var(--missed)"];
const $ = (id) => document.getElementById(id);
function esc(s) { return String(s).replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c])); }
function row(cells, head) {
  const tag = head ? "th" : "td";
  return "<tr>" + cells.map(c => `<${tag}${c.num ? ' class="num"' : ""}>${esc(c.v ?? c)}</${tag}>`).join("") + "</tr>";
}
$("min").textContent = DATA.minGroup;
$("legend").innerHTML = DATA.homeLabels.map((l, i) => `<span><i style="background:${COLORS[i]}"></i>${esc(l)}</span>`).join("");
$("compare").innerHTML = row(["Method", {v:"Flags",num:1}, {v:"High-turnover groups caught",num:1}, {v:"Missed",num:1}, {v:"False flags",num:1}], true)
  + DATA.compare.map(c => row([c.method, {v:c.flags,num:1}, {v:c.caught,num:1}, {v:c.missed,num:1}, {v:c.false,num:1}])).join("");

function show(i) {
  const t = DATA.terminals[i];
  document.querySelectorAll(".switch button").forEach(b => b.setAttribute("aria-pressed", String(+b.dataset.i === i)));
  $("k-drivers").textContent = t.kpi.drivers;
  $("k-left").textContent = t.kpi.left;
  $("k-turn").textContent = t.kpi["turnover %"] + "%";
  $("hidden").textContent = t.hidden ? `${t.hidden} drivers in groups too small to show are left out of every figure.` : "";
  $("step").textContent = t.step;
  $("why").textContent = t.why;
  $("bars").innerHTML = t.groups.map(g => {
    const segs = g.home.map((v, k) => `<span style="width:${v}%;background:${COLORS[k]}" title="${esc(DATA.homeLabels[k])}: ${v}%"></span>`).join("");
    return `<div class="bar-row"><div>${esc(g.group)} <span class="muted">(${g.drivers} drivers)</span></div>`
      + `<div class="bar" role="img" aria-label="${esc(g.group)}: ${g.home[0]}% on the promised day, ${g.home[3]}% missed">${segs}</div>`
      + `<div class="muted">${g.home[0]}% on time</div></div>`;
  }).join("");
  $("groups").innerHTML = row(["Group", {v:"Drivers",num:1}, {v:"Left",num:1}, {v:"Turnover",num:1}, {v:"Home time on the promised day",num:1}, {v:"Pay corrections per 100 paychecks",num:1}, {v:"Week-to-week miles swing",num:1}, {v:"Hours a week waiting for a load",num:1}], true)
    + t.groups.map(g => row([g.group, {v:g.drivers,num:1}, {v:g.left,num:1}, {v:g.turnover + "%",num:1}, {v:g.home[0] + "%",num:1}, {v:g.pay,num:1}, {v:g.swing + "%",num:1}, {v:g.wait,num:1}])).join("");
  $("evidence").innerHTML = row(["Problem", {v:"Share of driver-weeks",num:1}, {v:"Left, with it",num:1}, {v:"Left, same groups without it",num:1}, {v:"Departures beyond that",num:1}], true)
    + t.evidence.map(e => row([e.problem, {v:e.share + "%",num:1}, {v:e.with,num:1}, {v:e.without,num:1}, {v:e.extra,num:1}])).join("");
}
document.querySelectorAll(".switch button").forEach(b => b.addEventListener("click", () => show(+b.dataset.i)));
show(0);
</script>
</body>
</html>
"""

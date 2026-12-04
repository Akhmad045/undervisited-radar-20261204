#!/usr/bin/env python3
"""Undervisited Radar: rank the next Roblox breakout.

Reads one snapshot ({"snapshot_date": ..., "games": [...]}) from
/input/<id>.in and writes {"ranked": [...]} to /output/<id>.out.

Method, fitted on the kit's 12 public practice snapshots (68 known
breakouts, 2257 known non-breakouts, with every game's 30-day outcome):

* Each eligible game (visits < 25,000) gets a robust log-linear fit of its
  daily visits: one-day spikes are removed iteratively (a day more than
  2x its fitted value is dropped and the fit redone), so a single viral
  day cannot fake growth. The fit gives a growth slope, a current level
  (fitted value on the last day) and a residual (how noisy the series is).
* The slope is shrunk by reliability: few observed days or a noisy series
  means the slope is mostly noise. New launches (3 or fewer days of
  history) also get their level capped and their projected gain halved:
  in the practice data a 1-3 day launch at level 1500-3000 never broke
  out, while steady growers at level 800-1500 broke out 19% of the time.
* The 30-day future is projected with growth that decays: the daily rate
  grows at the shrunk slope, but the slope itself decays with a horizon
  set by staying power (favorites share and session length), because a
  game people favorite and play long keeps growing longer.
* Week kind: a snapshot whose best projected total is under 97,000 and
  which holds at most 6 clean growers is a no-breakout week, so the
  answer is an empty list. The three public no-breakout weeks top out
  at 86k-94k projected; every breakout week tops 100k.
* Otherwise the list length matches the estimated breakout count: the
  number of games projected to reach 100,000 total visits, clamped to
  1..10. Listing more than the breakout count only dilutes the score,
  and in a viral week (11+ breakouts) the denominator is fixed by the
  breakout count, so a full list of 10 is free.

Deterministic: no randomness, no time, no network. Pure stdlib.
Runs in well under the 2 s cap (a few hundred games, closed-form sums).
"""

import json
import math
import os
import sys

SPIKE_FAC = 2.0      # drop a day more than this x its fitted value
NZ_K = 5.0           # slope reliability: nz / (nz + NZ_K)
RSD_K = 1.0          # slope reliability: exp(-RSD_K * residual std)
SLOPE_CAP = 0.18     # fastest believable sustained daily log-growth
TAU0 = 45.0          # growth-persistence horizon in days, before staying power
NEW_CAP = 1200.0     # level cap for games with <= 3 days of history
NEW_Q = 0.5          # projected-gain factor for games with <= 3 days
COUNT_T = 80000.0    # a game projected past this counts toward list length
EMPTY_MAXPT = 97000.0  # best projection below this => maybe a no-breakout week
EMPTY_STRONG = 6     # ... if also at most this many clean growers
MIN_ELIGIBLE = 100   # empty rule only on full-size snapshots (ex1 has 1)


def linfit(pts):
    """Least squares slope/intercept of log-visits over day index."""
    n = len(pts)
    mx = sum(p[0] for p in pts) / n
    my = sum(p[1] for p in pts) / n
    den = sum((p[0] - mx) ** 2 for p in pts)
    if den == 0:
        return None
    s = sum((p[0] - mx) * (p[1] - my) for p in pts) / den
    return s, my - s * mx


def features(g):
    """Robust growth features of one game."""
    dv = g["daily_visits"]
    v = g["visits"]
    pts = [(i, math.log(d)) for i, d in enumerate(dv) if d > 0]
    for _ in range(3):
        if len(pts) <= 3:
            break
        f = linfit(pts)
        if not f:
            break
        s, b = f
        kept = [p for p in pts
                if math.exp(p[1]) <= SPIKE_FAC * math.exp(s * p[0] + b)]
        if len(kept) == len(pts) or len(kept) < 3:
            break
        pts = kept
    f = linfit(pts)
    if f:
        s, b = f
        level = math.exp(s * (len(dv) - 1) + b)
        rsd = math.sqrt(sum((y - (s * x + b)) ** 2 for x, y in pts) / len(pts))
    else:
        s, rsd = 0.0, 0.0
        level = math.exp(pts[0][1]) if pts else 0.0
    nz = len(pts)
    if nz <= 3 and level > NEW_CAP:
        level = NEW_CAP
    return {
        "v": v,
        "slope": s,
        "level": level,
        "rsd": rsd,
        "nz": nz,
        "fav": g["favorites"] / v if v else 0.0,
        "sess": g["avg_session_min"],
    }


def projected(ft):
    """Projected total visits 30 days after the snapshot."""
    w = (ft["nz"] / (ft["nz"] + NZ_K)) * math.exp(-RSD_K * ft["rsd"])
    s = max(0.0, min(ft["slope"], SLOPE_CAP)) * w
    stay = 0.7 + 0.6 * min(ft["fav"] / 0.08, 1.5) + 0.3 * min(ft["sess"] / 18.0, 1.5)
    tau = TAU0 * min(stay, 2.0)
    total = 0.0
    for t in range(1, 31):
        total += ft["level"] * math.exp(s * tau * (1.0 - math.exp(-t / tau)))
    gain = total
    if ft["nz"] <= 3:
        gain *= NEW_Q
    return ft["v"] + gain


def rank(snapshot):
    games = snapshot["games"]
    elig = [g for g in games if g["visits"] < 25000]
    scored = []
    strong = 0
    for g in elig:
        ft = features(g)
        if ft["slope"] > 0.10 and ft["rsd"] < 0.25:
            strong += 1
        scored.append((projected(ft), g["id"]))
    scored.sort(key=lambda r: (-r[0], r[1]))
    if not scored:
        return []
    if (len(elig) >= MIN_ELIGIBLE and scored[0][0] < EMPTY_MAXPT
            and strong <= EMPTY_STRONG):
        return []
    k = sum(1 for pt, _ in scored if pt >= COUNT_T)
    k = max(1, min(10, k))
    return [gid for _, gid in scored[:k]]


def main():
    if len(sys.argv) >= 3:
        in_path, out_path = sys.argv[1], sys.argv[2]
    else:
        # The container mounts the case at /input and /output. The local
        # process driver stands in for those mounts with env vars
        # (MAKEFUN_INPUT_DIR / MAKEFUN_OUTPUT_DIR), so honor them first.
        in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
        out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
        names = sorted(f for f in os.listdir(in_dir) if f.endswith(".in"))
        if not names:
            raise SystemExit("no .in file in %s" % in_dir)
        case = names[0][:-3]
        in_path = os.path.join(in_dir, names[0])
        out_path = os.path.join(out_dir, case + ".out")
        os.makedirs(out_dir, exist_ok=True)
    with open(in_path, "r", encoding="utf-8") as fh:
        snapshot = json.load(fh)
    ranked = rank(snapshot)
    # Belt and braces: the grader fails the whole test on an invalid
    # answer, so never emit more than 10 picks or an ineligible id,
    # whatever rank() returned.
    elig_ids = {g["id"] for g in snapshot["games"] if g["visits"] < 25000}
    ranked = [gid for gid in ranked if gid in elig_ids][:10]
    answer = {"ranked": ranked}
    text = json.dumps(answer, separators=(",", ":")) + "\n"
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write(text)


if __name__ == "__main__":
    main()

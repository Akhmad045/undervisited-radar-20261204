# Undervisited Radar — Rank the Next Roblox Breakout

[![u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![rank](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/Akhmad045/undervisited-radar-20261204/rank.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![reward](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/Akhmad045/undervisited-radar-20261204/reward.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)

A forecaster that reads one snapshot of Roblox games and ranks the
under-25,000-visit games most likely to pass 100,000 visits within the
next 30 days. Built for the make.fun bounty
[Undervisited Radar: Rank the Next Roblox Breakout](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
(referral code `4g7knchf`).

## How it works

Every eligible game gets a robust log-linear fit of its 14 daily visit
counts. One-day spikes are removed before fitting — a single viral day
cannot fake growth — which leaves a slope, a current level, and a
residual that says how noisy the series is. The slope is then shrunk by
how much it can be trusted: few observed days or a noisy series means
the slope is mostly noise. New launches (three or fewer days of
history) get their level capped and their projected gain halved, because
a launch that opens huge usually fades, while a steady grower at a
moderate level keeps climbing.

The 30-day future is projected with growth that decays over a horizon
set by staying power — the share of visits that became favorites and
the average session length — since a game people favorite and play long
keeps growing longer than one they bounce off.

Finally the week itself is judged. A snapshot whose best projected
total stays under 97,000 and which holds at most six clean growers is
a week where nothing breaks out, so the answer is an empty list. In the
kit's three public no-breakout weeks the best projection tops out at
86k–94k; every breakout week tops 100k. Otherwise the list length
matches the estimated breakout count — the number of games projected to
reach 100,000 total visits, clamped to 1–10 — because listing more
games than break out only dilutes the score, while in a viral week a
full list of ten costs nothing.

## Practice results

Checked against all 13 public examples with the kit's own checker
(`node examples/reference/checker/pack/main.ts`):

| case | kind | score | bar 0.4 |
|------|------|-------|---------|
| ex1  | example | 1.0000 | pass |
| p01–p03 | quiet | 0.61 / 0.61 / 0.64 | pass |
| p04–p06 | normal | 0.55 / 0.55 / 0.41 | pass |
| p07–p09 | viral | 0.63 / 0.78 / 0.61 | pass |
| p10–p12 | no-breakout | 1.00 (empty list) | pass |

13 of 13 pass at the 0.4 bar; 9 of 13 also clear the 0.6 bar. The
program is deterministic — two runs produce byte-identical output —
and runs in about 0.05 s per snapshot, far inside the 2 s cap.

## Run it

```sh
python3 main.py examples/input/p01.in /tmp/out/p01.out
```

With no arguments it reads the single `.in` file from `/input` and
writes the answer to `/output/<id>.out`, as the grader mounts it.
Standard library only — no network, no clock, no randomness.

## Files

- `main.py` — the entrypoint (the whole forecaster)
- `README.md` — this file
- `LICENSE` — MIT

## License

MIT — see `LICENSE`.

#!/usr/bin/env python3
"""Undervisited Radar: rank the next Roblox breakout.

Reads a snapshot of game records and writes a ranked list of at most 10
eligible game ids (visits < 25000) expected to pass 100,000 visits within
the 30 days after the snapshot, likeliest first.

Usage:
  python3 main.py                 scan /input/*.in, write /output/<id>.out
  python3 main.py <in> <out>      single-file mode (local testing)

Standard library only. Deterministic: identical bytes on re-runs.
"""

import glob
import json
import math
import os
import sys

ELIGIBLE_VISITS = 25000
TARGET_VISITS = 100000
MAX_PICKS = 10
DRIFT_GATE_MIN_GAMES = 50
DRIFT_GATE = 1.07
HORIZON_DAYS = 30.0


def clamp(x, lo, hi):
    return lo if x < lo else hi if x > hi else x


def level3_dampened(daily):
    """Mean of last 3 daily values, with a one-day spike dampened."""
    s = sorted(daily[-3:])
    base = (s[0] + s[1]) / 2.0
    if s[2] > 2.0 * base:
        s[2] = 1.5 * base
    return (s[0] + s[1] + s[2]) / 3.0


def log_slope_and_smooth(daily):
    """Least-squares slope of log(max(v,1)) vs day index over the last 7
    nonzero days, plus the std-dev of the fit residuals (>= 5 points)."""
    pts = [(i, v) for i, v in enumerate(daily) if v != 0][-7:]
    if len(pts) < 2:
        return 0.0, 9.9
    xs = [float(i) for i, _ in pts]
    ys = [math.log(max(v, 1)) for _, v in pts]
    n = len(pts)
    mx = sum(xs) / n
    my = sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    if sxx == 0.0:
        return 0.0, 9.9
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    g = sxy / sxx
    a = my - g * mx
    if n >= 5:
        var = sum((y - (a + g * x)) ** 2 for x, y in zip(xs, ys)) / n
        smooth = math.sqrt(var)
    else:
        smooth = 9.9
    return g, smooth


def rank_snapshot(data):
    games = data.get("games", [])

    # Week gate: a platform-wide drift below 1.07 means no-breakout week.
    if len(games) >= DRIFT_GATE_MIN_GAMES:
        first = sum(sum(g["daily_visits"][:7]) for g in games)
        second = sum(sum(g["daily_visits"][7:]) for g in games)
        if first == 0:
            drift = float("inf") if second > 0 else 1.0
        else:
            drift = second / first
        if drift < DRIFT_GATE:
            return []

    scored = []  # (rs, id, projected)
    growers = 0
    for g in games:
        visits = g["visits"]
        if visits >= ELIGIBLE_VISITS:
            continue
        daily = g["daily_visits"]
        nz = sum(1 for v in daily if v != 0)
        if nz == 0:
            continue
        fav = (g["favorites"] / visits) if visits else 0.0
        sess = g["avg_session_min"]
        age = g["days_since_release"]
        level3 = level3_dampened(daily)
        slope, smooth = log_slope_and_smooth(daily)

        if nz <= 4:
            # Launch: lottery ticket, few days of history.
            m = 2.0
            if fav >= 0.05:
                m += 2.0
            if sess >= 17.5:
                m += 2.0
            if age == 1:
                m += 1.0
            if m > 7.0:
                m = 7.0
            last_nonzero = [v for v in daily if v != 0][-2:]
            level = sum(last_nonzero) / len(last_nonzero)
            launch = True
        else:
            # Established: sustained growth + current level is the signal.
            if slope < 0.08:
                m = 0.7
            elif slope < 0.30:
                m = 5.0
            else:
                m = 5.0 if smooth <= 0.15 else 0.9
            q = clamp(1.0 + 2.0 * (fav - 0.045)
                      + 0.5 * (sess - 13.0) / 13.0, 0.85, 1.25)
            m *= q
            level = level3
            launch = False

        if nz >= 5 and slope >= 0.10 and level3 >= 300:
            growers += 1

        projected = visits + HORIZON_DAYS * level * m
        rs = projected * (0.5 if launch else 1.0)
        scored.append((rs, g["id"], projected))

    scored.sort(key=lambda t: (-t[0], t[1]))
    candidates = [t for t in scored if t[2] >= TARGET_VISITS]
    if not candidates:
        return []
    if growers >= 21:
        picks = candidates[:MAX_PICKS]
    else:
        top_rs = candidates[0][0]
        picks = [t for t in candidates if t[0] >= 0.5 * top_rs][:MAX_PICKS]
    return [t[1] for t in picks]


def process(in_path, out_path):
    with open(in_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    ranked = rank_snapshot(data)
    text = json.dumps({"ranked": ranked}, separators=(",", ":")) + "\n"
    out_dir = os.path.dirname(out_path)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    with open(out_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def main(argv):
    if len(argv) == 3:
        process(argv[1], argv[2])
        return 0
    if len(argv) == 1:
        os.makedirs("/output", exist_ok=True)
        for in_path in sorted(glob.glob("/input/*.in")):
            stem = os.path.splitext(os.path.basename(in_path))[0]
            process(in_path, os.path.join("/output", stem + ".out"))
        return 0
    sys.stderr.write("usage: main.py [<input-file> <answer-file>]\n")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))

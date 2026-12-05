[![Bounty](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![Rank](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/lxlatsdkd/roblox-radar/rank.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![Reward](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/lxlatsdkd/roblox-radar/reward.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)

# Undervisited Radar: Rank the Next Roblox Breakout

A forecaster that ranks undervisited Roblox games (under 25,000 visits) by
their expected visits 30 days after the snapshot, picking the ones most
likely to break out past 100,000 visits.

## Approach

- **Week gate:** if the whole platform's second-week daily visits drift
  below 1.07x the first week, the week is a no-breakout week and the
  answer is an empty list.
- **Sustained growth + current level:** for established games, the
  least-squares slope of log daily visits over the last 7 nonzero days
  decides the growth multiplier (flat games are damped hard, steady
  growers get the full multiplier, fast-but-noisy growers are damped),
  adjusted by a quality factor from favorites share and session length.
  The current level is the mean of the last 3 days with one-day spikes
  dampened.
- **Launches are lottery tickets:** games with 4 or fewer nonzero days
  get a multiplier from favorites, session length and release age, then
  a 0.5 discount on the ranking score.
- **List construction:** only games projected to reach 100,000 visits
  are candidates; in a viral week (21+ growers) all candidates are
  listed, otherwise only those within half of the top candidate's score.

## Run

```sh
python3 main.py <input-file> <answer-file>
```

With no arguments it scans `/input/*.in` and writes `/output/<id>.out`
for each case.

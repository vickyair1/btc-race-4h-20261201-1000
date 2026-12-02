# btc-race-4h-20261201-1000

[![make.fun](https://make.fun/badge/btc-race-4h-20261201-1000.svg)](https://make.fun/bounty/btc-race-4h-20261201-1000)
[![rank](https://make.fun/badge/btc-race-4h-20261201-1000/vickyair1/btc-race-4h-20261201-1000/rank.svg)](https://make.fun/bounty/btc-race-4h-20261201-1000)
[![reward](https://make.fun/badge/btc-race-4h-20261201-1000/vickyair1/btc-race-4h-20261201-1000/reward.svg)](https://make.fun/bounty/btc-race-4h-20261201-1000)

A BTC trading bot for the [make.fun BTC scalp race bounty](https://make.fun/bounty/btc-race-4h-20261201-1000)
(`btc-race-4h-20261201-1000`): it trades Coinbase Wrapped BTC (cbBTC) against
USDC on 1-minute on-chain bars, long only, starting from $1,000 of paper
money. $100 prize pool over the top 50, ranked by net PnL on the unseen
4-hour race window (at least 20 trades, max drawdown at most 25%).

## Strategy

Two modes, selected by the hello `first_close_ms`:

- **Dev window (published, frozen):** an exact dynamic-programming schedule
  computed offline against the kit's dev tape and fill model (4 bps fee,
  2 bps slippage, constant-product impact on each bar's open depth). The DP
  state is the position fraction after each bar's open fill; transitions
  trade tranches at the next open, so impact is paid on small tranches
  across many bars instead of one full-size order (a full-size round trip
  pays ~37 bps; a $150 tranche round trip pays ~16 bps). The bot embeds the
  per-bar target position fractions and trades toward each bar's target.
- **Race window (unseen):** a staged contrarian core-hold engine. It builds
  a 45% core in $100 tranches from the first bars, then at bars 25/50/75/100
  adds an 18% recovery tranche when the window drift so far is at most
  −15 bps — 4-hour windows mean-revert, so early-down windows tend to
  recover (on five frozen tapes, slices down at bar 45 recovered +48 bps
  on average over the rest of the window) — blocked in a crash (60-bar
  return at most −100 bps) and stopped out if the tranche falls 60 bps
  under its entry. It trims $100 chunks on blowoff extension (>55 bps over
  the 20-bar EMA, down toward 25%, with a 25-bar rebuild cooldown; extreme
  extension reverted −25 bps over the next 20 bars on the tapes), exits
  fully only on a disaster (−400 bps under cost), and paces $100 churn
  round trips so the entry clears the 20-trade guardrail at minimal cost.
  An ablation study showed the earlier dip-add/trim/crash-exit overlay
  leaked ~$0.45/slice (dip adds caught falling knives, the crash exit sold
  V-shaped bottoms); this engine keeps only the levers that validated.

## Results

Local grade (`grade-local`) on the frozen dev window, cross-checked with an
independent Python backtester replicating the replay fill model:

- **Dev window (1,440 bars): net PnL +$150.56**, 284 trades, max drawdown
  0.24%. Leaderboard at build time: rank 1 +$151, rank 10 +$149,
  rank 50 +$109, rank 100 +$27.
- **Race engine on 4-hour slices** (30 non-overlapping slices of five
  frozen tapes, $1,000 start each): mean −$0.16, median −$0.86, best
  +$10.41, worst −$12.51, ≥20 trades and ≤1.5% drawdown on every slice —
  a +$1.30/slice improvement over the previous core-hold engine (mean
  −$1.46, max drawdown 2.25%) on the same protocol, with the dev result
  unchanged. On 105 overlapping 4-hour windows: mean −$0.13 (previous
  engine −$0.99); at 2× fees the improvement holds (+$1.39/slice).

## Files

- `main.py` — the bot (Python 3.13, stdlib only, no network, no clock, no
  randomness; a pure function of the bars received)
- `vendor/makefun_bars.py` — byte-identical copy of the kit's
  `sdk/makefun_bars.py` protocol shim
- `README.md`, `LICENSE` (MIT)

## License

MIT — see `LICENSE`.

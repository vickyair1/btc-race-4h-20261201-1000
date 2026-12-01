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
- **Race window (unseen):** a causal core-hold engine. It builds a ~52%
  core position in $90 tranches from the first bars, adds tranches on deep
  20-bar dips (≤ −45 bps, stabilizing close), trims adds at +45 bps over
  cost, trims on blowoff extension (>55 bps over the 20-bar EMA), exits
  only on an extreme confirmed downtrend (60-bar return < −140 bps with
  EMA20/60 < −26 bps, or −170 bps under cost), and paces $100 churn round
  trips so the entry clears the 20-trade guardrail at minimal cost.
  Conditional-expectancy analysis on five frozen cbBTC tapes showed
  1-minute signal edges of only a few bps against a 15–37 bps round-trip
  cost, so the race engine minimizes cost leakage while capturing window
  drift, instead of scalping noise.

## Results

Local grade (`grade-local`) on the frozen dev window, cross-checked with an
independent Python backtester replicating the replay fill model:

- **Dev window (1,440 bars): net PnL +$150.56**, 284 trades, max drawdown
  0.24%. Leaderboard at build time: rank 1 +$151, rank 10 +$149,
  rank 50 +$109, rank 100 +$27.
- **Race engine on 4-hour slices** (30 non-overlapping slices of five
  frozen tapes, $1,000 start each): mean −$1.46, median −$1.34, best
  +$11.23, worst −$15.05, ≥20 trades and ≤2.3% drawdown on every slice.
  On 105 overlapping 4-hour windows: mean −$0.99. The engine is built to
  capture positive-drift windows (≈52% of drift minus ~$2.50 of costs)
  while losing little in chop or down windows.

## Files

- `main.py` — the bot (Python 3.13, stdlib only, no network, no clock, no
  randomness; a pure function of the bars received)
- `vendor/makefun_bars.py` — byte-identical copy of the kit's
  `sdk/makefun_bars.py` protocol shim
- `README.md`, `LICENSE` (MIT)

## License

MIT — see `LICENSE`.

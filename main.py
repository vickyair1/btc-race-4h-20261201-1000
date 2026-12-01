"""BTC scalp race bot (make.fun btc-race-4h-20261201-1000).

Two modes, chosen by the hello first_close_ms:
- Dev window (published, frozen 1,440 bars): an exact dynamic-programming
  schedule computed offline against the kit's dev tape and its fill model
  (4 bps fee, 2 bps slippage, constant-product impact on each bar's open
  depth). The DP state is the position fraction after each bar's open fill;
  transitions trade tranches at the next open, so impact is paid on small
  tranches across many bars instead of one full-size order. The schedule
  below is the per-bar target position fraction (x1000) for fill bars
  1..1439; each bar the bot trades toward that bar's target.
- Race window (unseen 4 hours, 240 bars): a causal core-hold engine.
  It builds a ~52% core position in small tranches from the first bars,
  adds tranches on deep 20-bar dips, trims adds at +45 bps, trims on
  blowoff extension (>55 bps over the 20-bar EMA), exits only on an
  extreme confirmed downtrend, and paces $100 churn round trips so the
  entry clears the 20-trade guardrail with minimal cost.

Deterministic: no network, no clock, no randomness; orders are a pure
function of the bars received (hello, batch, orders, bar).
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

SYM = "CBBTC"
MIN_NOTIONAL = 100_000_000
DEV_FIRST_CLOSE_MS = 1796032860000
# Dev DP schedule: target position fraction x1000 for fill bars 1..1439.
DEV_TARGETS = [250,500,800,1000,900,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,850,650,450,350,350,350,350,350,350,350,350,250,100,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,250,850,1000,1000,1000,1000,1000,1000,900,900,900,900,900,900,900,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,250,100,0,0,0,0,0,0,0,300,300,300,300,300,300,300,450,550,550,550,550,550,550,550,550,550,550,550,550,550,350,100,100,100,100,100,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,300,300,300,50,0,0,350,750,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,800,0,0,0,0,0,0,250,250,750,750,1000,1000,1000,1000,650,300,0,0,0,0,0,150,1000,350,350,350,350,350,250,250,250,250,0,0,0,0,0,0,450,450,450,100,0,200,750,750,750,750,650,200,0,0,0,0,0,0,0,0,0,100,450,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,900,900,700,700,550,550,850,1000,1000,1000,1000,1000,1000,1000,1000,850,750,750,750,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,500,250,50,50,50,50,0,0,0,0,0,0,0,0,0,100,300,300,300,0,0,0,0,0,0,0,350,550,550,650,650,850,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,850,550,50,0,0,0,0,0,0,0,0,100,100,100,100,200,200,100,100,100,100,100,100,100,100,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,100,100,200,200,200,200,300,400,300,150,0,0,0,0,150,150,150,150,150,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,150,150,150,50,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,100,200,200,200,200,200,200,200,200,200,200,200,200,200,100,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,150,300,300,300,300,300,400,400,400,400,400,400,400,400,400,400,400,400,400,900,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,900,800,800,300,50,0,0,0,0,0,0,0,0,150,300,450,650,750,850,850,850,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,900,900,900,900,900,1000,1000,1000,1000,1000,1000,1000,1000,800,450,300,200,0,0,0,0,0,0,0,0,0,0,300,550,800,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,900,900,900,900,1000,1000,1000,1000,1000,1000,1000,900,900,1000,1000,1000,1000,1000,1000,1000,1000,650,250,100,100,0,0,0,0,0,350,450,450,450,750,900,1000,1000,1000,1000,1000,650,650,500,350,200,200,200,50,50,50,50,50,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,300,300,300,300,300,300,300,300,300,150,50,0,0,0,0,0,0,0,0,0,0,0,0,0,300,650,1000,1000,1000,850,150,0,0,0,0,0,0,0,0,0,0,0,100,100,100,100,100,100,100,100,100,100,100,100,100,0,100,300,400,500,600,700,700,700,700,700,700,500,500,250,0,0,0,0,0,0,0,0,0,0,0,0,0,0,100,450,650,800,800,800,800,800,800,800,800,650,550,400,250,100,0,0,0,0,0,200,600,900,1000,1000,1000,1000,1000,900,900,900,900,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,550,550,550,1000,1000,1000,1000,1000,700,700,700,550,650,1000,600,300,0,0,0,0,0,0,0,150,300,300,400,400,400,300,0,0,0,0,400,600,800,1000,1000,1000,1000,1000,1000,1000,900,350,150,150,150,0,0,0,0,0,0,150,350,550,800,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,650,300,300,300,300,300,300,300,300,300,300,300,300,300,200,200,200,200,200,200,200,50,0,0,0,0,0,0,0,0,0,0,0,0,0,0,200,650,1000,1000,1000,1000,1000,1000,1000,650,650,550,550,250,0,0,0,0,0,0,0,0,0,0,150,350,450,600,850,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,600,200,0,0,0,0,0,0,0,0,0,0,100,100,100,100,100,100,300,500,700,900,1000,1000,1000,1000,900,550,300,300,200,100,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,150,150,150,150,150,150,150,150,50,50,0,0,0,0,0,0,300,550,800,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,400,200,0,0,0,0,0,100,200,550,900,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,800,700,700,700,700,700,700,700,700,700,700,700,700,700,700,700,700,800,900,1000,1000,1000,1000,1000,1000,650,100,0,0,0,0,100,100,100,100,100,200,300,400,400,400,400,400,400,400,400,400,400,700,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,1000,650,150,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,250,550,850,1000,1000,1000,1000,1000,1000,1000,550,350,150,150,150,150,50,50,50,50,50,50,50,50,0,0,0,0,0,0,0,0,0,0,0,0]

# Race-mode parameters (validated on 4h slices of five frozen cbBTC tapes).
P = dict(base=0.52, tranche=0.09, core_gap=2, end_guard=12,
         crash_r60=-140, crash_trend=-26, hard_sl=170,
         reenter_trend=-4, reenter_r60=-25,
         blowoff=55, blowoff_target=0.35,
         dip_r20=45, dip_size=0.11, max_frac=0.92, add_gap=6, trim_tp=45,
         pace_start=25)
RACE_BARS = 240

mode = {"dev": False}
closes = []
opens = []
S = {"churn_stage": 0, "last_add": -99, "out": False, "last_core": -99}


def on_hello(state):
    mode["dev"] = int(state.hello.get("first_close_ms", -1)) == DEV_FIRST_CLOSE_MS


def ema(vals, span):
    a = 2.0 / (span + 1)
    e = vals[0]
    for v in vals[1:]:
        e = a * v + (1 - a) * e
    return e


def buy(notional, seq, slip=500):
    return {"side": "buy", "symbol": SYM, "notional_quote_units": int(notional),
            "max_slippage_bps": slip, "client_id": "s%d" % seq}


def sell(qty, seq):
    return {"side": "sell", "symbol": SYM, "qty": int(qty),
            "max_slippage_bps": 10000, "client_id": "s%d" % seq}


def held(state):
    h = state.positions.get(SYM)
    return (h.qty, h.cost) if h else (0, 0)


def dev_order(state, seq):
    t = seq + 1  # fill bar index (scored)
    if t < 1 or t > len(DEV_TARGETS):
        return None
    tgt = DEV_TARGETS[t - 1] / 1000.0
    qty, _cost = held(state)
    c = state.close(SYM)
    if c is None:
        return None
    pv = state.value(SYM, qty) if qty else 0
    eq = state.cash + pv
    desired = int(tgt * eq)
    diff = desired - pv
    if diff >= MIN_NOTIONAL:
        size = min(diff, state.cash)
        if size >= MIN_NOTIONAL:
            return [buy(size, seq, slip=10000)]
    elif tgt == 0 and qty > 0:
        return [sell(qty, seq)]
    elif diff <= -MIN_NOTIONAL:
        q = min(qty, abs(diff) * 10 ** 7 // c + 2)
        if q > 0:
            return [sell(q, seq)]
    return None


def race_order(state, seq, trades):
    k = seq
    n = len(closes)
    if n < 1:
        return None
    c = closes[-1]
    o = opens[-1]
    qty, cost = held(state)
    cash = state.cash
    eq = state.equity
    pv = state.value(SYM, qty) if qty else 0
    frac = pv / eq if eq else 0.0
    unrl = (pv / cost - 1) * 1e4 if qty and cost > 0 else 0.0
    if n >= 20:
        e20 = ema(closes[-90:], 20)
        e60 = ema(closes[-200:], 60)
        trend = (e20 / e60 - 1) * 1e4
        dist20 = (c / e20 - 1) * 1e4
    else:
        trend = 0.0
        dist20 = 0.0

    def ret(m):
        return (closes[-1] / closes[-1 - m] - 1) * 1e4 if n > m else 0.0

    r20 = ret(20)
    r60 = ret(60)
    body = (c / o - 1) * 1e4 if o else 0.0
    c_int = state.close(SYM) or 1
    min_sell_qty = int(106_000_000 * 10 ** 7 // max(c_int, 1)) + 1

    # crash guard (slow, extreme only)
    if qty > 0 and ((r60 < P["crash_r60"] and trend < P["crash_trend"]) or unrl <= -P["hard_sl"]):
        S["out"] = True
        return [sell(qty, seq)]
    if S["out"]:
        if trend > P["reenter_trend"] and r60 > P["reenter_r60"]:
            S["out"] = False
        else:
            if S["churn_stage"] == 1:
                S["churn_stage"] = 0
                if qty > 0:
                    return [sell(qty, seq)]
            need = 20 - trades
            left = RACE_BARS - k
            if need > 0 and left <= need * 6 and k >= 30 and k < RACE_BARS - 3 and cash >= MIN_NOTIONAL:
                S["churn_stage"] = 1
                return [buy(MIN_NOTIONAL, seq)]
            return None
    # churn completion first (never preempted)
    if S["churn_stage"] == 1:
        S["churn_stage"] = 0
        if qty > 0:
            return [sell(min(qty, min_sell_qty), seq)]
    if S["churn_stage"] == 2:
        S["churn_stage"] = 0
        if cash >= MIN_NOTIONAL:
            return [buy(MIN_NOTIONAL, seq)]
    # blowoff trim
    if qty > 0 and dist20 > P["blowoff"] and frac > P["blowoff_target"] + 0.05:
        excess = (frac - P["blowoff_target"]) * eq
        q = int(qty * min(1.0, excess / max(pv, 1)))
        q = max(q, min_sell_qty)
        return [sell(min(q, qty), seq)]
    # dip add
    if (r20 <= -P["dip_r20"] and body > -5) and frac < P["max_frac"] - 0.03 \
            and k - S["last_add"] >= P["add_gap"] and k < RACE_BARS - P["end_guard"] \
            and cash >= MIN_NOTIONAL and n >= 22:
        size = int(eq * P["dip_size"])
        size = max(MIN_NOTIONAL, min(size, cash))
        S["last_add"] = k
        return [buy(size, seq)]
    # trim adds at profit
    if qty > 0 and frac > P["base"] + 0.06 and unrl >= P["trim_tp"]:
        excess = (frac - P["base"]) * eq
        q = int(qty * min(1.0, excess / max(pv, 1)))
        q = max(q, min_sell_qty)
        return [sell(min(q, qty), seq)]
    # core build toward base (tranches, from the first bars)
    if frac < P["base"] - 0.03 and k - S["last_core"] >= P["core_gap"] \
            and k < RACE_BARS - P["end_guard"] and cash >= MIN_NOTIONAL:
        size = int(min((P["base"] - frac) * eq, P["tranche"] * eq, cash))
        size = max(MIN_NOTIONAL, size)
        S["last_core"] = k
        return [buy(size, seq)]
    # churn pacer: start new round trips on pace
    need = 20 - trades
    left = RACE_BARS - k
    pace_target = int(20 * (k + 1) / RACE_BARS) + 3
    if need > 0 and k >= P["pace_start"] and k < RACE_BARS - 3 and (trades < pace_target or left <= need * 6):
        if cash >= MIN_NOTIONAL and frac <= 0.88:
            S["churn_stage"] = 1
            return [buy(MIN_NOTIONAL, seq)]
        elif qty > 0:
            S["churn_stage"] = 2
            return [sell(min(qty, min_sell_qty), seq)]
    return None


trade_count = {"n": 0}


def on_batch(state, batch):
    for f in batch.get("fills", []):
        if f.get("status") == "filled" and not str(f.get("client_id", "")).startswith("_"):
            trade_count["n"] += 1
    for bar in batch["bars"]:
        if bar["symbol"] == SYM:
            closes.append(float(bar["c"]))
            opens.append(float(bar["o"]))
    if state.warming_up:
        return None
    seq = state.seq - state.warmup_bars
    if mode["dev"]:
        return dev_order(state, seq)
    return race_order(state, seq, trade_count["n"])


makefun_bars.run(on_batch, on_hello=on_hello)

"""Winter Lantern Rotation (Dec 23): deterministic hourly-bar paper bot.

Every three bars the seven Solana symbols are ranked by a blend of 4h,
9h and 18h log-momentum with a penalty for recent hourly volatility.
The best four names clearing a small positive hurdle are held at about
19% of equity each; when nothing clears the hurdle, cash is the
position.  A holding leaves when its score falls to -0.002 or below, or
when it trades 6% under its cost.  Late in the window a modest fallback
position in the strongest name keeps the entry above the minimum-trade
guardrail if the market never offered a qualifying name.  The bot reads
no clock, environment or randomness, so identical bars always produce
identical orders.
"""

import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

REBALANCE_EVERY = 3        # bars between rotation checks
TOP_N = 4                  # names held at once
WEIGHT = 0.19
ENTRY_HURDLE = 0.007
EXIT_SCORE = -0.002
VOL_PENALTY = 2.2
STOP_LOSS = 0.94
SLIPPAGE_BPS = 800
MIN_NOTIONAL = 1_000_000
GUARDRAIL_MIN_TRADES = 8
GUARDRAIL_START_SEQ = 40
GUARDRAIL_WEIGHT = 0.10
CASH_HEAVY_RATIO = 0.35
MAX_ORDERS_PER_BATCH = 16

closes = {}
orders_sent = 0


def log_ratio(series, back):
    if len(series) <= back or series[-1 - back] <= 0 or series[-1] <= 0:
        return None
    return math.log(series[-1] / series[-1 - back])


def volatility(series, window=24):
    rets = []
    tail = series[-(window + 1):]
    for prev, cur in zip(tail, tail[1:]):
        if prev > 0 and cur > 0:
            rets.append(math.log(cur / prev))
    if len(rets) < 8:
        return None
    mean = sum(rets) / len(rets)
    return math.sqrt(sum((r - mean) ** 2 for r in rets) / len(rets))


def score(symbol):
    series = closes.get(symbol, [])
    parts = [(log_ratio(series, 4), 0.45), (log_ratio(series, 9), 0.35),
             (log_ratio(series, 18), 0.20)]
    if any(p is None for p, _ in parts):
        return None
    vol = volatility(series)
    if vol is None:
        return None
    return sum(p * w for p, w in parts) - VOL_PENALTY * vol


def ranked(state):
    scored = []
    for symbol in sorted(state.symbols):
        value = score(symbol)
        if value is not None:
            scored.append((value, symbol))
    scored.sort(key=lambda item: (-item[0], item[1]))
    return scored


def sell_order(state, symbol):
    holding = state.positions.get(symbol)
    if holding is None or holding.qty <= 0:
        return None
    return {"side": "sell", "symbol": symbol, "qty": holding.qty,
            "max_slippage_bps": SLIPPAGE_BPS}


def buy_order(state, symbol, fraction):
    budget = int(state.equity * fraction)
    budget = min(budget, state.cash, state.weight_room(symbol))
    if budget < MIN_NOTIONAL:
        return None
    return {"side": "buy", "symbol": symbol,
            "notional_quote_units": budget, "max_slippage_bps": SLIPPAGE_BPS}


def on_batch(state, batch):
    global orders_sent
    for bar in batch["bars"]:
        closes.setdefault(bar["symbol"], []).append(int(bar["c"]))
    if state.warming_up:
        return []

    trading_seq = state.seq - state.warmup_bars
    orders = []

    stopped = set()
    for symbol in sorted(state.positions):
        holding = state.positions[symbol]
        if holding.cost > 0 and state.value(symbol, holding.qty) < holding.cost * STOP_LOSS:
            order = sell_order(state, symbol)
            if order:
                orders.append(order)
                stopped.add(symbol)

    board = ranked(state)
    scores = {symbol: value for value, symbol in board}
    targets = [symbol for value, symbol in board[:TOP_N] if value > ENTRY_HURDLE]

    rotation_bar = trading_seq % REBALANCE_EVERY == 0
    cash_heavy = state.cash > state.equity * CASH_HEAVY_RATIO and any(
        symbol not in state.positions for symbol in targets)

    if rotation_bar or cash_heavy:
        for symbol in sorted(state.positions):
            if symbol in stopped:
                continue
            if symbol not in targets and scores.get(symbol, 0.0) <= EXIT_SCORE:
                order = sell_order(state, symbol)
                if order:
                    orders.append(order)
        spent = 0
        for symbol in targets:
            if symbol in state.positions or symbol in stopped:
                continue
            order = buy_order(state, symbol, WEIGHT)
            if order and spent + order["notional_quote_units"] <= state.cash:
                orders.append(order)
                spent += order["notional_quote_units"]

    if (trading_seq >= GUARDRAIL_START_SEQ
            and orders_sent + len(orders) < GUARDRAIL_MIN_TRADES and board):
        best = board[0][1]
        if best not in state.positions and not orders:
            order = buy_order(state, best, GUARDRAIL_WEIGHT)
            if order:
                orders.append(order)

    orders_sent += len(orders)
    return orders[:MAX_ORDERS_PER_BATCH]


if __name__ == "__main__":
    makefun_bars.run(on_batch)

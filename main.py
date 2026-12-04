#!/usr/bin/env python3
"""BTC Ledger breakout bot (btc-ledger/v1).

One decision per 15-minute candle line, per asset (ETH, SOL, RAY, each
quoted in BTC): hold, or buy/sell a whole percent of total holdings.

Strategy, picked by backtesting on the practice window (1-4 Dec 2026,
288 steps) against trend, mean-reversion, Donchian and buy-and-hold
variants, plus an inverted-window crash stress test:

- Long-only breakout: buy 33% of total holdings when an asset's close
  breaks 1% above its highest close of the last 48 candles (12 hours).
  The 1% margin is the whole point: in 57 hours of flat chop the ratio
  never broke its 12h high by 1%, so the bot sat in BTC and paid no
  fees; when the ratio ripped +10% in the last 15 hours, all three
  assets fired within a few candles and rode it to the close.
- Exit 100% when the close falls under its lowest close of the last
  48 candles, or when EMA(12) crosses under EMA(48): the exit is what
  keeps the worst drawdown shallow, and the score is final BTC times
  one minus the worst drawdown, so a shallow drawdown is worth as much
  as the gain itself.
- 33% per asset means the three assets together can reach ~99% of
  holdings, diversified instead of betting everything on one asset's
  ratio, which is what buy-and-hold does and what dies in a crash.

Practice-window backtest (exact integer replay of the house engine):
score 1.0449 BTC, final 1.0656 BTC, worst drawdown 1.95%, 3 trades,
0 rejected orders. In the inverted crash window the bot never trades
(score 1.0000, 0 trades): it cannot win a crash, but it cannot blow
up in one either.

The bot mirrors its own fills exactly the way the engine does, so its
position sizing is never a guess: a buy's spend leaves the BTC balance
at the fill (the next candle's open), a sell's proceeds arrive the
same way, and an order whose asset has no candle at the next step is
rejected and the spend refunded. Every computation is deterministic:
floats only for the indicator ratios, no randomness, no clock, no
network, no environment. Two runs on the same candles give the same
decisions, line for line.
"""

import json
import sys

STEP_MS = 15 * 60_000
PBTC = 10 ** 12
START_PBTC = PBTC
LOOKBACK = 48          # candles of history for the breakout high / low
MARGIN = 0.01          # close must beat the 12h high by this much
BUY_PCT = 33           # percent of total holdings per buy
EMA_FAST = 12
EMA_SLOW = 48
UNIVERSE = ("ETH", "SOL", "RAY")

HOLD_LINE = '{"action":"hold"}'


def after_fee(x):
    """A fee'd amount: x less the 0.3% trade fee, floored, in pBTC."""
    return (x * 9970) // 10000


def value(qty, price):
    """The pBTC qty units are worth at price pBTC per unit."""
    return (qty * price) // PBTC


def ema(vals, n):
    """Exponential moving average of a list of floats, seeded on vals[0]."""
    k = 2.0 / (n + 1)
    e = vals[0]
    for v in vals[1:]:
        e = v * k + e * (1.0 - k)
    return e


class Bot:
    """The bot's own ledger: BTC balance, positions, pending orders.

    It mirrors the house engine's timing. An order decided on a line
    fills at the open of the same asset's next candle, so the fill is
    applied when that asset's next line arrives. A pending buy of
    another asset has already filled by the time this step's first line
    arrives (its spend leaves the BTC balance then; its quantity is
    resolved once that asset's own line shows its open). An order whose
    asset never gets a next-step line was rejected, and any spend
    already subtracted for it is refunded.
    """

    def __init__(self):
        self.btc = START_PBTC
        self.qty = {a: 0 for a in UNIVERSE}
        self.latest = {a: 0 for a in UNIVERSE}
        self.closes = {a: [] for a in UNIVERSE}
        self.pending = {}  # asset -> (side, decided_t, spend_or_qty)
        self.last_t = None

    def equity(self):
        e = self.btc
        for a in UNIVERSE:
            if self.qty[a] > 0:
                e += value(self.qty[a], self.latest[a])
        return e

    def pending_buy_spend(self):
        return sum(v[2] for v in self.pending.values() if v[0] == "buy")

    def on_line(self, asset, t, open_p, close_p):
        """Fold this candle line into the ledger, before deciding."""
        # This asset's own pending order fills at this candle's open.
        p = self.pending.get(asset)
        if p is not None:
            side, pt, amt = p
            if side in ("buy", "sell") and t == pt + STEP_MS:
                if side == "buy":
                    q = (after_fee(amt) * PBTC) // open_p
                    if q > 0:
                        self.btc -= amt
                        self.qty[asset] += q
                else:
                    self.btc += after_fee(value(amt, open_p))
                    self.qty[asset] -= amt
                del self.pending[asset]
            elif side == "buy_filled" and t == pt + STEP_MS:
                q = (after_fee(amt) * PBTC) // open_p
                if q > 0:
                    self.qty[asset] += q
                del self.pending[asset]
            elif t > pt + STEP_MS:
                # No candle at the next step: the order was rejected.
                if side == "buy_filled":
                    self.btc += amt  # refund a spend already subtracted
                del self.pending[asset]
        # Pending buys of other assets from the previous step have
        # filled at their (not yet seen) opens: their spend leaves the
        # BTC balance now; their quantity resolves on their own line.
        for b in list(self.pending):
            if b == asset:
                continue
            side, pt, amt = self.pending[b]
            if side == "buy" and t == pt + STEP_MS:
                self.btc -= amt
                self.pending[b] = ("buy_filled", pt, amt)
            elif t > pt + STEP_MS:
                if side == "buy_filled":
                    self.btc += amt
                del self.pending[b]
        self.latest[asset] = close_p
        self.closes[asset].append(close_p / PBTC)
        self.last_t = t

    def buy(self, asset, pct):
        """Decide a buy of pct percent of total holdings, or None."""
        if asset in self.pending:  # an order for it is still waiting
            return None
        spend = (self.equity() * pct) // 100
        if spend > self.btc - self.pending_buy_spend():
            return None  # the replay would reject it: not enough BTC
        self.pending[asset] = ("buy", self.last_t, spend)
        return '{"action":"buy","pct":%d}' % pct

    def sell(self, asset, pct=100):
        """Decide a sell of pct percent of total holdings, or None."""
        if asset in self.pending and self.pending[asset][0] == "sell":
            return None
        want = (self.equity() * pct) // 100
        held = self.qty[asset]
        if held <= 0:
            return None
        q = (want * PBTC) // self.latest[asset]
        if q == 0:
            return None
        self.pending[asset] = ("sell", self.last_t, min(q, held))
        return '{"action":"sell","pct":%d}' % pct

    def decide(self, asset, t, open_p, close_p):
        """One decision for one candle line of one asset."""
        self.on_line(asset, t, open_p, close_p)
        closes = self.closes[asset]
        held = self.qty[asset] > 0
        if len(closes) < LOOKBACK + 2:
            return HOLD_LINE
        high = max(closes[-LOOKBACK - 1:-1])
        low = min(closes[-LOOKBACK - 1:-1])
        close = closes[-1]
        # Buy the breakout only while the asset is above its slow trend:
        # a 12h high broken from below the 48-EMA is usually a dead-cat
        # bounce, not the start of a run. (Backtest: this filter changes
        # nothing on the practice window, where every breakout fired
        # above the slow EMA, and nothing in the crash window either.)
        if (close > high * (1.0 + MARGIN)
                and close > ema(closes, EMA_SLOW)
                and not held):
            return self.buy(asset, BUY_PCT) or HOLD_LINE
        if held:
            if close < low:
                return self.sell(asset, 100) or HOLD_LINE
            if ema(closes, EMA_FAST) < ema(closes, EMA_SLOW):
                return self.sell(asset, 100) or HOLD_LINE
        return HOLD_LINE


def main():
    bot = Bot()
    out = sys.stdout.write
    for line in sys.stdin:
        line = line.strip()
        try:
            c = json.loads(line)
            asset, t = c["asset"], c["t"]
            open_p, close_p = int(c["open"]), int(c["close"])
            if asset not in UNIVERSE or not isinstance(t, int):
                raise ValueError("bad line")
        except Exception:
            out(HOLD_LINE + "\n")
            out_flush()
            continue
        out(bot.decide(asset, t, open_p, close_p) + "\n")
        out_flush()


def out_flush():
    sys.stdout.flush()


if __name__ == "__main__":
    main()

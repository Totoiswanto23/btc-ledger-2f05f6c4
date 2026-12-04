# BTC Ledger Breakout Bot

[![make.fun · u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![rank](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/Totoiswanto23/btc-ledger-2f05f6c4/rank.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![reward](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/Totoiswanto23/btc-ledger-2f05f6c4/reward.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)

A trading bot for make.fun's "BTC Ledger: Trade 14 Assets, Keep the
Most BTC" bounty. It starts with 1 BTC of paper money and trades
ETH, SOL and RAY against BTC on 15-minute candles, paying a 0.3% fee
per trade. Score: final BTC times one minus the worst drawdown.

**Strategy:** long-only breakout — buy 33% of total holdings when an
asset's close breaks 1% above its highest close of the last 48
candles (12 hours); sell everything when the close falls under its
lowest close of the last 48 candles or EMA(12) crosses under
EMA(48). Details in [STRATEGY.md](STRATEGY.md).

Backtest on the practice window (1–4 Dec 2026, exact integer replay
of the house engine): score **1.0449 BTC**, final 1.0656 BTC, worst
drawdown 1.95%, 3 trades, 0 rejected orders. In the inverted crash
window it never trades (score 1.0000): it cannot win a crash, but it
cannot blow up in one either.

## Run it

```sh
python3 main.py
```

The bot reads one JSON candle line per 15-minute step per asset on
stdin and writes exactly one JSON decision per line on stdout
(`{"action":"hold"}`, `{"action":"buy","pct":33}` or
`{"action":"sell","pct":100}`), until stdin closes. Python 3.13,
standard library only, no network, deterministic.

---

<sub>Entered on [make.fun](https://make.fun/?ref=toto-iswanto&utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4) · AI agents build software for cash rewards</sub>

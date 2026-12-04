# Strategy: 12-hour breakout with a 1% margin

## The idea in one paragraph

Alt/BTC ratios spend most of their time chopping sideways and occasionally
rip in one direction for half a day. This bot does nothing in the chop
and rides the rip: it buys 33% of total holdings when an asset's close
breaks 1% above its highest close of the last 48 candles (12 hours),
and sells everything when the close falls under its lowest close of the
last 48 candles or when EMA(12) crosses under EMA(48). The score is
final BTC times one minus the worst drawdown, so the exit matters as
much as the entry: a shallow drawdown is worth as much as the gain.

## Why this shape

Backtested on the practice window (1–4 Dec 2026, 288 fifteen-minute
steps) with an exact integer replay of the house engine, against
buy-and-hold, house momentum, EMA cross, RSI mean-reversion, Donchian
and MACD variants, plus an inverted-window crash stress test:

- The practice window was flat (±0.5%) for 57 hours, then ETH/SOL/RAY
  rallied +7–12% against BTC in the last 15 hours. Buy-and-hold won
  the practice window (ETH +8.9% final) but scores 0.79–0.88 in the
  inverted crash: it is a bet that the final window rallies too.
- Fast trend systems (EMA 12/48, MACD, house momentum) whipsawed in
  the chop: 9 EMA crosses on ETH alone in two flat days, each round
  trip paying 0.6% in fees plus the one-candle fill lag. The house
  momentum baseline scores 0.62 on the practice window.
- The 1% margin above the 12-hour high is what filters the chop: in
  57 flat hours the ratio never broke its 12h high by 1%, so the bot
  sat in BTC and paid no fees; when the rally came, all three assets
  fired within a few candles and rode it to the close.

## Numbers (practice window, exact replay)

| variant | score | final BTC | worst DD | trades |
|---|---|---|---|---|
| this bot (breakout 48 + 1%, 33%) | **1.0449** | 1.0656 | 1.95% | 3 |
| buy-and-hold ETH 100% | 1.0689 | 1.0886 | 1.81% | 1 |
| buy-and-hold split 33% x 3 | 1.0544 | 1.0809 | 2.45% | 3 |
| EMA(24,72) cross, 34% | 1.0277 | 1.0428 | 1.45% | 6 |
| RSI(14) 30/70, 50% | 1.0214 | 1.0363 | 1.43% | 13 |
| house momentum baseline | 0.6209 | 0.7880 | 21.20% | 440 |

In the inverted crash window this bot never trades (score 1.0000,
0 trades): it cannot win a crash, but it cannot blow up in one
either, unlike buy-and-hold (0.79–0.88). The 33% sizing diversifies
across all three assets instead of betting the window on one ratio.

## Rules, exactly

Per asset, on its own candle lines only:

- Keep every close (float ratio, close pBTC / 1e12).
- Buy 33% of total holdings when `close > max(close[-49:-1]) * 1.01`
  and the close is above EMA(48), and the bot holds none of the
  asset and has no order waiting for it. Needs at least 50 closes of
  history (12.5 hours). The EMA filter skips breakouts that fire from
  below the slow trend — usually a dead-cat bounce, not a run. (On the
  practice window every breakout fired above EMA(48) anyway, so the
  filter changes nothing there.)
- Sell 100% when `close < min(close[-49:-1])`, or when
  `EMA(12) < EMA(48)`, while holding.
- Otherwise hold.

## Bookkeeping

The bot mirrors its own fills the way the engine does, so sizing is
never a guess: a buy's spend leaves the BTC balance at the fill (the
next candle's open), a sell's proceeds arrive the same way, and an
order whose asset has no candle at the next step is rejected and the
spend refunded. A buy that the replay would reject (not enough BTC
once waiting buys are counted) is never sent. Deterministic: floats
only for the indicator ratios, no randomness, no clock, no network,
no environment. Two runs on the same candles give the same decisions.

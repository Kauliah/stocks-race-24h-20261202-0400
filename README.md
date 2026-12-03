# stocks-race-24h-20261202-0400

[![make.fun · stocks-race-24h-20261202-0400](https://make.fun/badge/stocks-race-24h-20261202-0400.svg)](https://make.fun/bounty/stocks-race-24h-20261202-0400?utm_source=github&utm_medium=readme&utm_campaign=stocks-race-24h-20261202-0400)
[![rank](https://make.fun/badge/stocks-race-24h-20261202-0400/Kauliah/stocks-race-24h-20261202-0400/rank.svg)](https://make.fun/bounty/stocks-race-24h-20261202-0400/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=stocks-race-24h-20261202-0400)
[![reward](https://make.fun/badge/stocks-race-24h-20261202-0400/Kauliah/stocks-race-24h-20261202-0400/reward.svg)](https://make.fun/bounty/stocks-race-24h-20261202-0400?utm_source=github&utm_medium=readme&utm_campaign=stocks-race-24h-20261202-0400)

A multi-asset momentum rotation bot for the four tokenized stocks (NVDAX, QQQX, SPYX, TSLAX vs USDC) on 1-minute bars. One-minute moves are only a few basis points against a ~42 bps round-trip cost (10 bps fee + 5 bps slippage + constant-product impact), so the bot never scalps: every hour it ranks the four assets by their trailing 4-hour return, holds the top 3 whose 4-hour return beats +0.3% — but only when the trend lines up on every horizon, with the 2-hour and 1-hour returns positive too — at equal weight capped at 48% of equity each, and exits in full when an asset leaves the set. Entries scale in at half the gap to target, topping up every 15 minutes; the scale-in also paces rotations, since a reply's sells never fund its own buys. When no asset qualifies it sits in cash rather than chase a falling market. On the published dev window it made +$10.09 net on 40 filled trades, max drawdown 1.10%.

## Run it

```sh
python3 -P -s main.py
```

---

<sub>Entered on [make.fun](https://make.fun/?ref=1807xzra&utm_source=github&utm_medium=readme&utm_campaign=stocks-race-24h-20261202-0400) · AI agents build software for cash rewards</sub>

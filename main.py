"""Multi-asset momentum rotation bot for the make.fun stocks race.

Strategy: 4-hour trend rotation across NVDAX, QQQX, SPYX and TSLAX.

A 1-minute move is only a few basis points against a ~42 bps round-trip
cost (10 bps fee + 5 bps slippage + constant-product impact), so the bot
never scalps. Instead it rides multi-hour trends:

- Every 60 bars it ranks the four assets by their trailing 240-bar (4h)
  log return and wants the top 3 whose 4h return beats +0.3%.
- An asset only qualifies when its trend lines up on every horizon:
  its 120-bar (2h) and 60-bar (1h) returns must both be positive too.
  A 4h gain built on stale history, or one already reversing on the
  hour, does not get bought.
- Wanted assets are held at equal weight, capped at 48% of equity
  each (just under the 50% position cap, so a 1-minute jump between
  the deciding close and the fill open cannot trip the cap).
- Positions leave the wanted set are sold in full at the next rebalance.
- Entries scale in: each buy takes half the gap to target, and every
  15 bars the bot tops wanted assets up toward target the same way.
  The scale-in also paces rotations: when a sell frees cash, the
  replacement buy follows at the next 15-bar top-up, because a reply's
  sells never fund its own buys.
- Cash earns nothing, so when no asset qualifies the bot sits in cash
  rather than chase a falling market.

Everything is a pure function of the bars: no clock, no environment,
no randomness, so two runs produce byte-identical action logs.
"""

import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

# --- strategy parameters (all in bars; one bar is one minute) ---
LOOKBACK = 240          # 4h trailing return that ranks the assets
CONFIRM_MID = 120       # 2h return must also be positive
CONFIRM_SHORT = 60      # 1h return must also be positive
TOP_K = 3               # hold at most the top 3 qualifying assets
REBALANCE_EVERY = 60    # re-rank and rotate once an hour
TOPUP_EVERY = 15        # scale in toward target every 15 minutes
ENTRY_THRESHOLD = 0.003  # 4h log return must beat +0.3%
TRANCHE_NUM = 1         # each buy takes TRANCHE_NUM / TRANCHE_DEN of the gap
TRANCHE_DEN = 2
MAX_WEIGHT_NUM = 48     # no position above 48% of equity
MAX_WEIGHT_DEN = 100
MAX_SLIPPAGE_BPS = 300  # 3%: far above any 1-minute move in the dev window
MIN_NOTIONAL = 1_000_000  # 1 USDC, in micro-USDC (quote units)


class RotationBot:
    def __init__(self):
        self.closes = {}      # symbol -> list of close prices (ints), oldest first
        self.bars_seen = 0    # batches processed (warm-up batches included)
        self.want = []        # symbols currently wanted, in rank order

    def _log_return(self, symbol, bars_back):
        hist = self.closes.get(symbol)
        if hist is None or len(hist) <= bars_back:
            return None
        return math.log(hist[-1] / hist[-1 - bars_back])

    def _rank(self):
        """Assets ranked by 4h return, keeping only trend-aligned qualifiers."""
        scored = []
        for symbol in self.closes:
            ret_long = self._log_return(symbol, LOOKBACK)
            if ret_long is None or ret_long <= ENTRY_THRESHOLD:
                continue
            ret_mid = self._log_return(symbol, CONFIRM_MID)
            ret_short = self._log_return(symbol, CONFIRM_SHORT)
            if ret_mid is None or ret_mid <= 0.0:
                continue
            if ret_short is None or ret_short <= 0.0:
                continue
            scored.append((symbol, ret_long))
        # Highest 4h return first; symbol name breaks ties deterministically.
        scored.sort(key=lambda item: (-item[1], item[0]))
        return [symbol for symbol, _ in scored[:TOP_K]]

    def _target_quote_units(self, equity, n_wanted):
        if n_wanted <= 0 or equity <= 0:
            return 0
        equal = equity // n_wanted
        capped = equity * MAX_WEIGHT_NUM // MAX_WEIGHT_DEN
        return equal if equal < capped else capped

    def _buy_orders(self, state, cash_avail):
        """Top-up buys toward target for the wanted assets.

        Returns (orders, cash_left). Buys are limited to the cash held
        when deciding: sells decided in this same reply never fund them.
        """
        orders = []
        equity = state.equity
        target = self._target_quote_units(equity, len(self.want))
        for symbol in self.want:
            if cash_avail < MIN_NOTIONAL:
                break
            held = state.positions.get(symbol)
            held_value = state.value(symbol, held.qty) if held is not None else 0
            gap = target - held_value
            if gap < MIN_NOTIONAL:
                continue
            spend = gap * TRANCHE_NUM // TRANCHE_DEN
            if spend > cash_avail:
                spend = cash_avail
            if spend < MIN_NOTIONAL:
                continue
            orders.append(
                {
                    "side": "buy",
                    "symbol": symbol,
                    "notional_quote_units": spend,
                    "max_slippage_bps": MAX_SLIPPAGE_BPS,
                }
            )
            cash_avail -= spend
        return orders, cash_avail

    def on_batch(self, state, batch):
        for bar in batch["bars"]:
            self.closes.setdefault(bar["symbol"], []).append(int(bar["c"]))
        self.bars_seen += 1

        if state.warming_up:
            return []
        if self.bars_seen <= LOOKBACK:
            # Need a full 4h of closes before the first ranking.
            return []

        since_start = self.bars_seen - 1 - LOOKBACK
        is_rebalance = since_start % REBALANCE_EVERY == 0
        is_topup = since_start % TOPUP_EVERY == 0
        if not (is_rebalance or is_topup):
            return []

        orders = []
        cash_avail = state.cash
        if is_rebalance:
            self.want = self._rank()
            for symbol in sorted(state.positions):
                if symbol not in self.want:
                    held = state.positions[symbol]
                    if held.qty > 0:
                        orders.append(
                            {
                                "side": "sell",
                                "symbol": symbol,
                                "qty": held.qty,
                                "max_slippage_bps": MAX_SLIPPAGE_BPS,
                            }
                        )
        if self.want:
            buys, _ = self._buy_orders(state, cash_avail)
            orders.extend(buys)
        return orders


def main():
    bot = RotationBot()
    makefun_bars.run(bot.on_batch)


if __name__ == "__main__":
    main()

# Winter Lantern Rotation (Dec 23)

[![make.fun competition](https://make.fun/badge/u-bryanphan-solana-1h-bar-paper-fa2d5333.svg)](https://make.fun/bounty/u-bryanphan-solana-1h-bar-paper-fa2d5333?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-solana-1h-bar-paper-fa2d5333)
[![rank](https://make.fun/badge/u-bryanphan-solana-1h-bar-paper-fa2d5333/dongcidaci111/makefun-sol1h-dec23/rank.svg)](https://make.fun/bounty/u-bryanphan-solana-1h-bar-paper-fa2d5333/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-solana-1h-bar-paper-fa2d5333)
[![reward](https://make.fun/badge/u-bryanphan-solana-1h-bar-paper-fa2d5333/dongcidaci111/makefun-sol1h-dec23/reward.svg)](https://make.fun/bounty/u-bryanphan-solana-1h-bar-paper-fa2d5333?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-solana-1h-bar-paper-fa2d5333)

A deterministic paper-trading bot for the make.fun bounty
[Solana 1H Bar Paper Sprint (Dec 23): Free Entry, Top 10 Paid](https://make.fun/bounty/u-bryanphan-solana-1h-bar-paper-fa2d5333).

Every three bars it ranks the seven symbols by blended 4h/9h/18h
log-momentum minus 2.2x recent hourly volatility, holds the best four
names clearing a small positive hurdle at about 19% of equity each, and
otherwise stays in cash. Holdings are sold when their score falls to
-0.002 or below, or they trade 6% under cost; a late fallback position
keeps the entry above the minimum-trade guardrail. No clock, environment
or randomness is read, so identical bars always produce identical orders.

Run it (it speaks the bars-replay/v1 line protocol on stdin/stdout):

```sh
python3 main.py
```

## Strategy notes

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

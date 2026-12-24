# Phase 1 Domain Notes

**Phase name and number:** Phase 1, Foundations

## Terms used in this phase

| Term | Plain-language meaning | Simple example with numbers |
| --- | --- | --- |
| Order book | The two queues of waiting orders for one coin: buyers on one side, sellers on the other | Bids: 100.00 × 2, 99.99 × 5. Asks: 100.01 × 1, 100.02 × 4 |
| Bid | A waiting buy order: the price someone will pay and how much they want | "Buy 2 SOL at 100.00" |
| Ask | A waiting sell order: the price someone will accept and how much they offer | "Sell 1 SOL at 100.01" |
| Best bid / best ask | The highest bid and the lowest ask — the two prices at the front of the queues | Best bid 100.00, best ask 100.01 |
| Spread | Best ask minus best bid; the gap between what buyers pay and sellers receive right now | 100.01 − 100.00 = 0.01. As a share of the mid price: 0.01 / 100.005 ≈ 0.01% |
| Mid price | The average of best bid and best ask; a quick "fair price" reference | (100.00 + 100.01) / 2 = 100.005 |
| Price level | One row of the book: a price and the total quantity waiting at that price | Level 1 ask: 100.01 × 1; Level 2 ask: 100.02 × 4 |
| Depth (top-20 snapshot) | How much quantity sits on the visible levels around the price | Sum of the 20 best bids: 9.16 BTC; sum of the 20 best asks: 6.29 BTC (one BTCUSDT snapshot during testing) |
| Snapshot | One complete frozen picture of the top N levels, sent as one message | Every 1000 ms Binance sends the top 20 bids and 20 asks as one JSON message (~1.3 KB) |
| WebSocket stream | A connection that stays open so the exchange pushes new data to you the instant it exists | Binance pushes a new BTCUSDT snapshot at 12:00:00, 12:00:01, 12:00:02, ... |
| REST call | A one-off request/answer over HTTP; you ask, you get one reply, the connection closes | `GET /api/v3/depth?symbol=BTCUSDT&limit=20` returns one book, then nothing until you ask again |
| `lastUpdateId` | Binance's running update counter for the book | One snapshot had `lastUpdateId` 106,002,182,421; the next second it was higher — if it jumps oddly or goes backwards, data may have been missed |

## Why each term matters for liquidity risk

- **Spread** is the simplest thermometer of liquidity: in calm, deep markets it is a tick or two; when market makers get scared or pull orders, it widens. A sudden, persistent widening of the spread is one of the earliest signs that liquidity is drying up.
- **Depth (top-20 levels)** tells you whether the spread is backed by real size. A tight spread with only 0.01 BTC on each side is fragile: one small trade moves the price. Depth is the weight behind the price.
- **Order book vs. trades:** the book is *intent* (what people are willing to do), not what happened. Risk of "liquidity drying up" is about the book thinning before and during sharp moves, which is why we track it.
- **Snapshot vs. stream cadence:** a per-second snapshot means our view has one-second resolution; a lot can happen inside a second during a crash. The cadence is a deliberate trade-off (storage vs. detail) and must be stated when interpreting any risk spike.
- **`lastUpdateId`** is a cheap data-quality check: gaps in the sequence mean we missed messages, so a computed depth drop could be a data problem rather than a real market event.
- **WebSocket vs. REST** matters for risk because risk is time-sensitive: a book fetched by polling is already stale when it arrives, which is exactly the wrong property for detecting a fast drying-up of liquidity.

## What it tells you

- The **current best price** to buy and sell, and the **spread** (immediate trading cost).
- How much **visible quantity** is stacked within the top 20 levels on each side, and how **balanced** the two sides are (e.g. 9.16 BTC bids vs 6.29 BTC asks means more visible buying interest than selling at that moment).
- How **actively** the book is changing: whether the `lastUpdateId` keeps moving, whether prices are drifting, and how often snapshots arrive.
- That the data is **live and well-formed** (fields present, 20 levels each side, timestamps consistent).

## What it does not tell you, and common misunderstandings

- **A narrow spread does not mean deep liquidity.** Best bid and best ask can be 0.01 apart with almost nothing behind them. Spread shows the price gap; depth shows the size; you need both.
- **Top-20 depth is not the whole market.** There are orders deeper in the book (level 50, level 200), hidden/iceberg orders, and other exchanges. Our 20 levels cover only the nearest slice, and on a calm BTC book that slice may span only a few dollars around the price.
- **The book shows intent, not trades.** Orders can be cancelled in milliseconds; large "walls" can be spoofed to look like support or resistance and vanish when someone trades into them. Book depth alone cannot tell you whether a wall is real.
- **A snapshot does not show what happened between seconds.** Big cancellations and sweeps can occur and partly reverse inside one second; the 1-second snapshot only shows the net result.
- **Order book data cannot predict price direction.** Imbalance (more bids than asks) has some short-term information value, but a thin book does not say which way the price will go — only that it can move further for the same trade size. This project flags liquidity risk, not price direction.
- **Quantity at a price is not money.** 9 BTC at 49,000 is very different from 9 SOL at 100; comparing depth across coins needs notional value (price × quantity), which we will compute in the metrics phase.
- **Not all "missing depth" is real:** a gap in `lastUpdateId` or a dropped WebSocket can make depth look thin when the market is fine. Data-quality checks must come before risk conclusions.

## One real market situation where this concept showed up

**12 March 2020 ("Black Thursday").** As fear about COVID-19 hit global markets, Bitcoin fell roughly 40% in a single day, from around 7,900 to around 4,800 USDT. During the fastest part of the drop, order books on major crypto exchanges thinned dramatically: the visible bid depth that normally absorbed normal sell orders vanished, spreads widened sharply, and large market sells pushed the price through many price levels with very little quantity at each. The key lesson for this project: the crash was not only a price event, it was a *liquidity* event — the book got thin first (or at the same time), so trades that would normally move the price by a few dollars moved it by hundreds. This is exactly the pattern our depth and spread metrics are designed to catch, and why we record the book continuously rather than only prices.

## Quick questions to test yourself

1. Best bid is 250.10 with 3 units waiting; best ask is 250.16 with 1 unit waiting. What is the spread, and what is the mid price?
2. BTCUSDT has a 0.01 spread with 20 BTC on the bid and 20 BTC on the ask; SOLUSDT has a 0.02 spread with only 200 SOL on each side. Which book is more likely to stay stable through a large sell order, and why is spread alone not enough to answer?
3. You notice `lastUpdateId` jumps by a huge amount between two snapshots and `bid_levels` drops to 9. Is that a liquidity warning or a data problem? How would you tell the difference?

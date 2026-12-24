# Phase 1 Interview Notes

**Phase name and number:** Phase 1, Foundations

## Thirty-second summary

I set up the repository for a real-time crypto liquidity monitor and built a Python connector that opens a WebSocket to Binance's partial book depth stream. Every second it receives the top 20 bid and ask levels for BTCUSDT, parses the JSON snapshot, and logs the best bid, best ask, spread and level counts. I used asyncio for the long-lived connection, config in YAML, a pinned virtual environment, and logging instead of print.

## Likely questions

- *Why a WebSocket and not a REST call?*
  A REST call asks for the book once and closes; to stay current you would poll every few seconds and miss everything in between. A WebSocket stays open and Binance pushes every snapshot the moment it exists, so there are no gaps between asks.

- *What is an order book?*
  The two lists of waiting orders: bids (buy offers) and asks (sell offers), each price paired with the quantity wanted. The top of each list is the best price available right now.

- *What is the spread and why does it matter?*
  Spread is best ask minus best bid. On BTCUSDT I saw 49010.88 minus 49010.87 = 0.01 USDT. It is the immediate cost of trading: a wide spread means liquidity is thin or uncertain, a tight one means it is cheap to trade right now.

- *Why the partial book depth stream (`@depth20@1000ms`) instead of the diff depth stream (`@depth`)?*
  Partial depth sends a complete top-20 snapshot every second, which is exactly the data plan. The diff stream sends only changes, so I would have to buffer and merge updates into a book myself — more moving parts, and a single missed message corrupts the book. Snapshotting is simpler and robust for Phase 1; we can still keep the update IDs for checking later.

- *Where does config live and why?*
  Connection settings are in `config/settings.yaml` (URL, depth, interval, coin) and the coin list is in `config/coins.yaml`, so changing a coin or interval needs no code edit. Secrets would go in `.env` (gitignored); Phase 1 needs none because the market data feed is public.

- *Why a virtual environment and pinned versions?*
  `.venv` isolates this project's packages so nothing else on the machine can break it, and `websockets==17.4` / `PyYAML==6.0.5` make the setup reproducible — a new release cannot silently change behaviour.

- *Why `logging` instead of `print`?*
  Log lines get timestamps, levels and a logger name automatically, and can later be sent to files or a monitoring tool without changing the code. `print` cannot.

- *What does `lastUpdateId` in the snapshot mean?*
  Binance's running counter for the order book. It increases as the book changes; keeping it lets us detect gaps or out-of-order data — useful when we add the silver-layer checks.

- *Why is the output for spread something like `0.00999999999476131`?*
  Prices arrive as strings and are converted with `float()`. Binary floating point cannot represent 0.01 exactly, so subtracting gives a tiny tail. It is a display issue, not a data bug; we round when presenting.

## One thing that broke and how I fixed it

My first automated test run (7 seconds, output redirected to a file) showed only one snapshot line. I first suspected the feed had slowed down. Instead of changing the connector, I wrote a small check that timed four consecutive messages directly: they arrived at 1.75 s, 2.75 s, 3.75 s and 4.75 s — exactly 1.00 s apart, after about 1.75 s to connect. So the code was fine and the test measurement was the problem; I stopped trusting a single redirected run for timing.

## One thing I would improve with more time

Stream all five coins instead of only BTCUSDT (either five connections or one combined stream URL), and add reconnect with backoff so the process survives hours of running without a manual restart. Both are planned for Phase 2.

## Numbers I can quote

- **1 snapshot per second** per coin (`@depth20@1000ms`), connection setup about **1.75–2 seconds**.
- **20 bid levels + 20 ask levels** = **40 price-quantity pairs** per snapshot.
- One raw snapshot message: about **1.3 KB** (1,327 bytes).
- If every snapshot is 1.3 KB: 1,327 × 86,400 ≈ **115 MB per coin per day** raw (about 0.57 GB/day for five coins). Compressed Parquet in Delta will be much smaller.
- During testing: BTCUSDT best bid / ask around **48,989–49,025 USDT**, spread **0.01 USDT** ≈ **0.00002% of mid price**; top-20 depth at one check: about **9.16 BTC** on the bid side and **6.29 BTC** on the ask side; `lastUpdateId` around **106,002,182,421**.

# Sample phase documents: Phase 1, Foundations

This shows how each real file will look, filled in. The content is an example.

## decisions.md

# Phase 1 Decisions Log

**Problem:** We need live order book data from a crypto exchange, and a way to look at it before building anything bigger.

**Options considered**

| Option | Pros | Cons |
| --- | --- | --- |
| Binance WebSocket | Free, no login, very fast updates | Needs a stable connection |
| Binance REST polling | Simple | Too slow, misses updates |
| Paid data vendor | Clean data | Costs money, hides the engineering |

**Chosen:** Binance WebSocket.

**Why:** It gives real streaming data for free, and handling a live stream is exactly the data engineering skill we want to show.

**Trade-offs:** If the connection drops, we lose data until it reconnects. We handle that in Phase 2.

**Risks:** Exchange changes its feed format. We would notice because parsing fails.

## walkthrough.md

# Phase 1 Code Walkthrough

**Goal:** Connect to Binance and print live order book updates.

**Files:** `src/connect_feed.py` opens the connection and prints messages.

### Block 1: imports

```python
import asyncio
import json
import websockets
```

- **What it does:** Loads three tools. `asyncio` lets the program wait for messages without freezing. `json` reads the message format. `websockets` holds the live connection open.
- **Why:** A live feed never ends, so we need a tool built for waiting.
- **If removed:** The program cannot connect at all.

### Block 2: the listener

```python
async def listen():
    url = "wss://stream.binance.com:9443/ws/btcusdt@depth"
    async with websockets.connect(url) as ws:
        async for message in ws:
            data = json.loads(message)
            print(data)
```

- **What it does:** Opens the connection to the Bitcoin order book stream, then loops forever. Each message is turned from text into a Python dictionary and printed.
- **Why this way:** `async for` means we handle each update the moment it arrives.
- **Key term:** Order book depth update, a list of changed buy and sell offers.

**Connects to:** Phase 2 replaces `print` with sending data into Kafka.

## run-guide.md

# Phase 1 Run Guide

**Before you start:** Python 3.11 installed, internet connection.

1. Create a virtual environment: `python -m venv venv`
2. Activate it: `venv\Scripts\activate`
3. Install the library: `pip install websockets`
4. Run: `python src/connect_feed.py`

**You should see:** Lines of text scrolling, each with bids and asks.

**Common errors:** If you see a connection refused message, check your internet or VPN.

**Stop:** Press Control and C.

## interview-notes.md

# Phase 1 Interview Notes

**Thirty-second summary:** I connected to Binance’s live WebSocket and streamed real order book updates, as the starting point for a liquidity risk pipeline.

**Likely questions**

- *Why WebSocket and not REST?* WebSocket pushes updates instantly. REST would miss changes between requests.
- *What is an order book?* The list of waiting buy and sell offers at each price.

**What broke:** Connection dropped after a few hours. Fixed with reconnect logic in Phase 2.

**Numbers:** About 10 updates per second for one coin.

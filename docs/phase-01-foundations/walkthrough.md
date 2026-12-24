# Phase 1 Code Walkthrough

**Phase name and number:** Phase 1, Foundations

## Goal

Connect to Binance's WebSocket, receive a fresh top-20 order book snapshot every second, and log the best bid, best ask and spread.

## Files in this phase and what each one does

| File | What it does |
| --- | --- |
| `src/ingestion/binance_connector.py` | The live connector: loads settings, builds the stream URL, opens the WebSocket and logs a one-line summary of every snapshot |
| `config/settings.yaml` | Connection settings: Binance WebSocket base URL, depth levels (20), snapshot interval (1000 ms), and the coin to listen to in Phase 1 |
| `config/coins.yaml` | The five pairs the project monitors (BTCUSDT, ETHUSDT, SOLUSDT, BNBUSDT, XRPUSDT) |
| `requirements.txt` | The two pinned packages for this phase: `websockets==17.4`, `PyYAML==6.0.5` |
| `.gitignore`, `.env.example` | Keep `.env`, `data/` and `.venv` out of Git; placeholder for secrets (none needed yet) |
| `README.md` | One-page project overview and folder map |
| `docs/architecture/roadmap.md`, `docs/templates.md` | Copies of the roadmap and the documentation templates |

## Code blocks

### Block 1: imports

```python
import asyncio
import json
import logging
from pathlib import Path

import websockets
import yaml
from websockets.exceptions import ConnectionClosed
```

- **What it does:** Loads the standard-library tools (`asyncio`, `json`, `logging`, `Path`), the WebSocket client (`websockets`), the YAML reader (`yaml`) and one exception class (`ConnectionClosed`).
- **Why it is written this way:** `asyncio` lets the program wait for messages without freezing or spinning; `json` turns the text message from Binance into a Python dictionary; `Path` builds file paths that work without hard-coded strings; the third-party imports are grouped separately and pinned in `requirements.txt`.
- **What would break if removed:** Without `websockets` the program cannot connect; without `asyncio` there is no `async`/`await`; without `json` the message stays a string we cannot index; without `ConnectionClosed` the disconnect handler cannot catch anything.

### Block 2: logger and project paths

```python
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)

# This file sits in src/ingestion/, so the project root is two folders up.
PROJECT_ROOT = Path(__file__).resolve().parents[2]
SETTINGS_PATH = PROJECT_ROOT / "config" / "settings.yaml"
```

- **What it does:** Configures logging once (time, level, logger name, message) and gives this file its own named logger. Then it works out the project root from the file's own location and points at `config/settings.yaml`.
- **Why it is written this way:** `logging` is used instead of `print` so every line carries a timestamp and level, and later phases can send logs to files. Building the settings path from `__file__` means the script finds its config no matter which folder you run it from; `parents[2]` is `binance_connector.py -> ingestion -> src -> repo root`.
- **What would break if removed:** Without the `basicConfig` call, log lines lose format and default level; without the path lines there is no way to locate the settings file. If `parents[2]` were changed to `parents[1]`, the script would look for `src/config/settings.yaml` and fail with `FileNotFoundError`.

### Block 3: reading settings

```python
def load_settings(path: Path) -> dict:
    """Read the Binance section of config/settings.yaml."""
    with open(path, "r", encoding="utf-8") as file:
        return yaml.safe_load(file)["binance"]
```

- **What it does:** Opens the YAML file, parses it with `yaml.safe_load`, and returns just the `binance` section as a dictionary (base URL, depth levels, snapshot interval, Phase 1 coin).
- **Why it is written this way:** `safe_load` only builds plain Python data (no arbitrary objects), and keeping settings in a file means changing the coin or interval is a two-second edit with no code change. Short function with one job.
- **What would break if removed:** The connector would have to hard-code the URL and options, breaking the "configuration in config files" rule; and an edit to `settings.yaml` would do nothing.

### Block 4: building the stream URL

```python
def build_stream_url(settings: dict, symbol: str) -> str:
    """Build the partial book depth URL: top N levels, one snapshot per interval.

    Example: btcusdt@depth20@1000ms -> top 20 levels, a fresh snapshot every second.
    """
    stream = (
        f"{symbol.lower()}@depth{settings['depth_levels']}"
        f"@{settings['snapshot_interval_ms']}ms"
    )
    return f"{settings['ws_base_url']}/ws/{stream}"
```

- **What it does:** Turns three settings plus a symbol into the exact Binance stream address, e.g. `wss://stream.binance.com:9443/ws/btcusdt@depth20@1000ms`.
- **Why it is written this way:** Binance stream names are always lowercase, so `symbol.lower()` handles `BTCUSDT`. Keeping the naming rule in one function means the same code works for all five coins in Phase 2 without editing the string.
- **What would break if removed:** The URL would be hard-coded inside `listen`, so you could not change coin, depth or interval from config, and the other four coins would need copy-pasted URLs.

### Block 5: summarising one snapshot

```python
def summarize(snapshot: dict) -> dict:
    """Pull out the numbers we care about: best bid, best ask and the spread."""
    best_bid = float(snapshot["bids"][0][0])
    best_ask = float(snapshot["asks"][0][0])
    return {
        "update_id": snapshot["lastUpdateId"],
        "best_bid": best_bid,
        "best_ask": best_ask,
        "spread": best_ask - best_bid,
        "bid_levels": len(snapshot["bids"]),
        "ask_levels": len(snapshot["asks"]),
    }
```

- **What it does:** From one snapshot dictionary, takes the first bid and first ask (the best prices), converts the price strings to numbers, and returns a small summary dictionary with the update id, best bid, best ask, spread (ask minus bid) and how many levels each side has.
- **Why it is written this way:** Binance sends both prices and quantities as strings like `"48988.62"`, so `float(...)` is required before subtraction. `bids[0]` is the highest-priced buy and `asks[0]` is the lowest-priced sell because Binance sorts bids best-first and asks best-first. Separating "pull out the numbers" from "print them" keeps the function testable later.
- **What would break if removed:** `listen` would log raw JSON (long, unreadable); if `float` were dropped, `best_ask - best_bid` would fail with `TypeError` because you cannot subtract two strings. If Binance ever returns an empty `bids` list, `bids[0]` would raise `IndexError` — worth noting for later hardening.

### Block 6: the live listener

```python
async def listen(settings: dict, symbol: str) -> None:
    """Keep the WebSocket open and log every snapshot as it arrives."""
    url = build_stream_url(settings, symbol)
    logger.info("Connecting to %s", url)
    try:
        async with websockets.connect(url) as websocket:
            logger.info("Connected. Waiting for snapshots (Ctrl+C to stop)...")
            async for message in websocket:
                snapshot = json.loads(message)
                logger.info("%s %s", symbol, summarize(snapshot))
    except ConnectionClosed as error:
        logger.warning("Connection closed: %s", error)
```

- **What it does:** Opens the WebSocket connection, then loops over incoming messages forever. Each message is parsed from JSON, summarised, and logged. If the server closes the connection, it logs a warning instead of crashing with a traceback.
- **Why it is written this way:** `async with` guarantees the connection is closed when the block exits; `async for` handles each message the instant it arrives and lets the program stay idle in between without burning CPU. Logging with `%s` placeholders is the recommended style (the message is only formatted if it is actually logged). Reconnect logic is deliberately left for Phase 2.
- **What would break if removed:** This is the part that actually keeps the connection open; without it nothing streams. If `try/except ConnectionClosed` were removed, a dropped connection would print a full traceback instead of a clean warning. If `async for` were replaced with a single `recv()`, you would get one snapshot and exit.

### Block 7: entry point

```python
def main() -> None:
    settings = load_settings(SETTINGS_PATH)
    try:
        asyncio.run(listen(settings, settings["phase1_symbol"]))
    except KeyboardInterrupt:
        logger.info("Stopped by user.")


if __name__ == "__main__":
    main()
```

- **What it does:** Reads the settings, starts the async event loop with `listen`, and catches Ctrl+C so stopping the script prints a friendly line instead of a traceback.
- **Why it is written this way:** `asyncio.run` is the standard way to start an async program; the `if __name__ == "__main__"` guard means the file can later be imported (for tests or by the Phase 2 producer) without immediately connecting.
- **What would break if removed:** Without `asyncio.run`, the `async def listen` would never execute. Without the `__main__` guard, any future `import` would start a live connection as a side effect.

## Key terms explained simply

- **Order book:** the list of waiting buy orders (bids) and sell orders (asks) at each price, with quantities. Like a shop's order queue split into two lines.
- **Bid / ask:** a bid is what someone will pay right now; an ask is what someone will sell for right now.
- **Best bid / best ask:** the highest bid and the lowest ask — the first entries in Binance's `bids` and `asks` lists.
- **Spread:** `best ask - best bid`. On BTCUSDT during testing: `49010.88 - 49010.87 = 0.01 USDT`, about 0.00002% of the price.
- **Snapshot:** one complete picture of the top 20 levels on each side, sent as a JSON message.
- **Partial book depth stream:** Binance's stream that pushes a fresh top-N snapshot every N milliseconds; `@depth20@1000ms` means 20 levels, every 1000 ms.
- **`lastUpdateId`:** Binance's running counter for the book; it grows with every update and can be used later to spot missed or out-of-order data.
- **WebSocket:** a connection that stays open so the server can push messages; the opposite of a REST call, where the client asks and the server answers once and closes.
- **REST call:** a one-off request/response over HTTP. You ask "what is the book?" and get one answer.
- **asyncio / `async`/`await`:** Python's way of waiting for slow network events without blocking the program. `async for` means "give me the next message whenever it arrives".
- **JSON:** the text format Binance sends, e.g. `{"lastUpdateId": 106002182421, "bids": [["49010.87", "1.23"], ...], "asks": [...]}` — becomes a Python dict after `json.loads`.
- **YAML:** a human-friendly settings format (indentation, `key: value`) read with `yaml.safe_load`.
- **Virtual environment (`.venv`):** a private folder of installed packages for this project only, so upgrades elsewhere cannot break it.
- **Pinned version:** writing `websockets==17.4` instead of just `websockets` so the exact version is reproducible.
- **Logging:** Python's `logging` module: timestamped, levelled messages (INFO, WARNING, ...) that can later go to files.

## How this code connects to the previous and next phase

- **Previous:** none — this is the first phase; it creates the repository, the config files and the connector everything else builds on.
- **Next (Phase 2, Kafka ingestion):** the connector becomes a Kafka producer: instead of only logging the summary, each snapshot is published to a Kafka topic (one per coin), the connector listens to all five coins, reconnect logic is added, and Docker comes in to run Kafka. The functions `load_settings`, `build_stream_url` and `listen` are reused as they are; `summarize` stays useful for logging.

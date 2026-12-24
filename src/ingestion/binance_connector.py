"""Phase 1: connect to Binance and log live order book snapshots.

Run from the project root:
    .venv\\Scripts\\python.exe src\\ingestion\\binance_connector.py
"""

import asyncio
import json
import logging
from pathlib import Path

import websockets
import yaml
from websockets.exceptions import ConnectionClosed

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)

# This file sits in src/ingestion/, so the project root is two folders up.
PROJECT_ROOT = Path(__file__).resolve().parents[2]
SETTINGS_PATH = PROJECT_ROOT / "config" / "settings.yaml"


def load_settings(path: Path) -> dict:
    """Read the Binance section of config/settings.yaml."""
    with open(path, "r", encoding="utf-8") as file:
        return yaml.safe_load(file)["binance"]


def build_stream_url(settings: dict, symbol: str) -> str:
    """Build the partial book depth URL: top N levels, one snapshot per interval.

    Example: btcusdt@depth20@1000ms -> top 20 levels, a fresh snapshot every second.
    """
    stream = (
        f"{symbol.lower()}@depth{settings['depth_levels']}"
        f"@{settings['snapshot_interval_ms']}ms"
    )
    return f"{settings['ws_base_url']}/ws/{stream}"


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


def main() -> None:
    settings = load_settings(SETTINGS_PATH)
    try:
        asyncio.run(listen(settings, settings["phase1_symbol"]))
    except KeyboardInterrupt:
        logger.info("Stopped by user.")


if __name__ == "__main__":
    main()

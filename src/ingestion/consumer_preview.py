"""Phase 2: watch the order book topics and log a one-line summary per message.

This is a preview tool to see live messages flowing through Kafka. The real
consumer of these topics is the Spark job in Phase 3.

Run from the project root (press Ctrl+C to stop):
    .venv\\Scripts\\python.exe src\\ingestion\\consumer_preview.py
"""

import asyncio
import json
import logging
from pathlib import Path

import yaml
from aiokafka import AIOKafkaConsumer

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SETTINGS_PATH = PROJECT_ROOT / "config" / "settings.yaml"
COINS_PATH = PROJECT_ROOT / "config" / "coins.yaml"


def load_config() -> tuple[dict, list[str]]:
    """Return (kafka settings, topic names)."""
    with open(SETTINGS_PATH, "r", encoding="utf-8") as file:
        kafka = yaml.safe_load(file)["kafka"]
    with open(COINS_PATH, "r", encoding="utf-8") as file:
        coins = [coin["symbol"] for coin in yaml.safe_load(file)["coins"]]
    topics = [f"{kafka['topic_prefix']}.{symbol.lower()}" for symbol in coins]
    return kafka, topics


async def watch(kafka: dict, topics: list[str]) -> None:
    """Subscribe to all topics and log the best bid/ask of every snapshot."""
    consumer = AIOKafkaConsumer(
        *topics,
        bootstrap_servers=kafka["bootstrap_servers"],
        group_id="crypto-liquidity-preview",
        auto_offset_reset="latest",
        enable_auto_commit=False,
    )
    await consumer.start()
    logger.info("Watching %s (press Ctrl+C to stop)", ", ".join(topics))
    try:
        async for record in consumer:
            symbol = record.key.decode("utf-8")
            snapshot = json.loads(record.value)
            best_bid = float(snapshot["bids"][0][0])
            best_ask = float(snapshot["asks"][0][0])
            mid = (best_bid + best_ask) / 2
            spread = best_ask - best_bid
            spread_bps = spread / mid * 10000
            logger.info(
                "%s partition=%d offset=%d lastUpdateId=%d "
                "bid=%.8g ask=%.8g spread=%.8g (%.4f bps) levels=%dx%d",
                symbol,
                record.partition,
                record.offset,
                snapshot["lastUpdateId"],
                best_bid,
                best_ask,
                spread,
                spread_bps,
                len(snapshot["bids"]),
                len(snapshot["asks"]),
            )
    finally:
        await consumer.stop()


def main() -> None:
    kafka, topics = load_config()
    try:
        asyncio.run(watch(kafka, topics))
    except KeyboardInterrupt:
        logger.info("Stopped preview.")


if __name__ == "__main__":
    main()

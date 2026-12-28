"""Phase 2: publish live Binance order book snapshots into Kafka topics.

One topic per coin (orderbook.<coin>). The message value is the raw JSON
snapshot exactly as Binance sent it; the message key is the coin symbol.

Run from the project root:
    .venv\\Scripts\\python.exe src\\ingestion\\kafka_producer.py

If the Binance stream drops, the producer waits with exponential backoff
(1 s, 2 s, 4 s, ... up to 30 s) and reconnects automatically.
A background recording is stopped cleanly by creating logs\\STOP
(the recording.py script does this for you).
"""

import asyncio
import logging
from pathlib import Path

import websockets
import yaml
from aiokafka import AIOKafkaProducer
from aiokafka.errors import KafkaError
from websockets.exceptions import WebSocketException

from binance_connector import build_stream_url

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SETTINGS_PATH = PROJECT_ROOT / "config" / "settings.yaml"
COINS_PATH = PROJECT_ROOT / "config" / "coins.yaml"
STOP_FILE = PROJECT_ROOT / "logs" / "STOP"

BACKOFF_START_SECONDS = 1
BACKOFF_MAX_SECONDS = 30


def load_config() -> tuple[dict, dict, list[str]]:
    """Return (binance settings, kafka settings, coin symbols)."""
    with open(SETTINGS_PATH, "r", encoding="utf-8") as file:
        settings = yaml.safe_load(file)
    with open(COINS_PATH, "r", encoding="utf-8") as file:
        coins = [coin["symbol"] for coin in yaml.safe_load(file)["coins"]]
    return settings["binance"], settings["kafka"], coins


async def publish_coin(
    producer: AIOKafkaProducer, binance: dict, symbol: str, topic: str
) -> None:
    """Stream one coin from Binance forever, publishing every snapshot.

    If the stream drops or cannot connect, wait with exponential backoff
    (1 s, 2 s, 4 s, ... up to 30 s) and connect again.
    """
    url = build_stream_url(binance, symbol)
    delay = BACKOFF_START_SECONDS
    while True:
        logger.info("Connecting %s -> %s", symbol, topic)
        try:
            async with websockets.connect(url) as websocket:
                logger.info("%s connected", symbol)
                async for message in websocket:
                    metadata = await producer.send_and_wait(
                        topic,
                        value=message.encode("utf-8"),
                        key=symbol.encode("utf-8"),
                    )
                    delay = BACKOFF_START_SECONDS  # a message arrived: reset backoff
                    logger.info(
                        "Published %s -> %s partition=%d offset=%d bytes=%d",
                        symbol,
                        topic,
                        metadata.partition,
                        metadata.offset,
                        len(message),
                    )
            logger.warning("%s stream ended, reconnecting in %ds", symbol, delay)
        except KafkaError as error:
            logger.warning(
                "%s Kafka publish failed (%s), retrying in %ds", symbol, error, delay
            )
        except (WebSocketException, OSError, TimeoutError) as error:
            logger.warning(
                "%s connection problem (%s), reconnecting in %ds", symbol, error, delay
            )
        await asyncio.sleep(delay)
        delay = min(delay * 2, BACKOFF_MAX_SECONDS)


async def wait_for_stop_file(tasks: list[asyncio.Task]) -> None:
    """Cancel the publish tasks when logs/STOP appears."""
    while not STOP_FILE.exists():
        await asyncio.sleep(0.5)
    logger.info("Stop file found, shutting down")
    for task in tasks:
        task.cancel()


async def run() -> None:
    """Start one Binance task per coin and keep them all running."""
    binance, kafka, coins = load_config()
    producer = AIOKafkaProducer(
        bootstrap_servers=kafka["bootstrap_servers"],
        acks="all",
        client_id="crypto-liquidity-producer",
    )
    await producer.start()
    logger.info("Producer connected to Kafka at %s", kafka["bootstrap_servers"])
    tasks = [
        asyncio.create_task(
            publish_coin(
                producer,
                binance,
                symbol,
                f"{kafka['topic_prefix']}.{symbol.lower()}",
            )
        )
        for symbol in coins
    ]
    stop_watcher = asyncio.create_task(wait_for_stop_file(tasks))
    try:
        await asyncio.gather(*tasks)
    except asyncio.CancelledError:
        # Ctrl+C cancels us too, so only swallow it for the stop-file case.
        if not STOP_FILE.exists():
            raise
    finally:
        stop_watcher.cancel()
        for task in tasks:
            task.cancel()
        await producer.stop()
        logger.info("Producer stopped, pending messages flushed")


def main() -> None:
    try:
        asyncio.run(run())
    except KeyboardInterrupt:
        logger.info("Stopped by user.")


if __name__ == "__main__":
    main()

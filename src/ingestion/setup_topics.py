"""Phase 2: create one Kafka topic per coin. Safe to run more than once.

Run from the project root:
    .venv\\Scripts\\python.exe src\\ingestion\\setup_topics.py
"""

import asyncio
import logging
from pathlib import Path

import yaml
from aiokafka.admin import AIOKafkaAdminClient, NewTopic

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
    """Return (kafka settings, coin symbols) from the two YAML config files."""
    with open(SETTINGS_PATH, "r", encoding="utf-8") as file:
        kafka = yaml.safe_load(file)["kafka"]
    with open(COINS_PATH, "r", encoding="utf-8") as file:
        coins = [coin["symbol"] for coin in yaml.safe_load(file)["coins"]]
    return kafka, coins


async def create_missing_topics(kafka: dict, coins: list[str]) -> None:
    """Create a topic for every coin that does not have one yet."""
    admin = AIOKafkaAdminClient(bootstrap_servers=kafka["bootstrap_servers"])
    await admin.start()
    try:
        existing = set(await admin.list_topics())
        wanted = [f"{kafka['topic_prefix']}.{symbol.lower()}" for symbol in coins]
        to_create = [
            NewTopic(
                name=name,
                num_partitions=kafka["num_partitions"],
                replication_factor=kafka["replication_factor"],
                topic_configs={"retention.ms": str(kafka["retention_ms"])},
            )
            for name in wanted
            if name not in existing
        ]
        if not to_create:
            logger.info("All %d topics already exist: %s", len(wanted), wanted)
            return
        await admin.create_topics(to_create)
        logger.info("Created: %s", [topic.name for topic in to_create])
    finally:
        await admin.close()


def main() -> None:
    kafka, coins = load_config()
    asyncio.run(create_missing_topics(kafka, coins))


if __name__ == "__main__":
    main()

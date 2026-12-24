# Real-Time Crypto Liquidity Risk Monitor

A data engineering project that streams live Binance order book data through Kafka and Spark into a Delta Lake on MinIO, computes liquidity metrics, detects moments when liquidity is drying up, and shows it on a Streamlit dashboard with an AI assistant that explains the risk.

## Status

**Phase 1: Foundations** complete — repository setup and the live Binance connector (`src/ingestion/binance_connector.py`).

- Phase 1 documentation: [docs/phase-01-foundations/run-guide.md](docs/phase-01-foundations/run-guide.md) (guide) · [walkthrough](docs/phase-01-foundations/walkthrough.md) · [decisions](docs/phase-01-foundations/decisions.md) · [interview notes](docs/phase-01-foundations/interview-notes.md) · [domain notes](docs/phase-01-foundations/domain-notes.md)
- Full 10-phase plan: [docs/architecture/roadmap.md](docs/architecture/roadmap.md)

## Project rules

- Locked technology decisions and working rules: [FREECODE.md](FREECODE.md)
- Phase documentation templates: [docs/templates.md](docs/templates.md)

## Repository layout

| Path | What lives there |
| --- | --- |
| `config/` | Coins to monitor and pipeline settings |
| `src/ingestion/` | Binance connector and Kafka producers (Phase 1-2) |
| `src/streaming/` | Spark Structured Streaming jobs (Phase 3) |
| `src/batch/` | Historical download and ETL (Phase 4) |
| `src/metrics/` | Spread, depth, slippage (Phase 5) |
| `src/models/` | Risk detection and MLflow tracking (Phase 6) |
| `src/app/` | Streamlit dashboard (Phase 7) |
| `src/rag/` | Embeddings, retrieval, assistant (Phase 8) |
| `src/common/` | Shared helpers and logging |
| `airflow/dags/` | Airflow batch DAGs (Phase 9) |
| `tests/` | Automated tests |
| `data/` | Local-only raw files and checkpoints (never committed) |
| `docs/` | Architecture, templates, one folder per phase, report, paper |

## Data

Five major pairs: BTC, ETH, SOL, BNB, XRP. Live recording keeps the top 20 order book levels, one snapshot per second. Historical data is about one year of trades and klines for the same coins. The lakehouse itself lives in MinIO (bronze, silver and gold buckets), not in this repository.

# Real-Time Crypto Liquidity Risk Monitor

A data engineering project that streams live Binance order book data through Kafka and Spark into a Delta Lake on MinIO, computes liquidity metrics, detects moments when liquidity is drying up, and shows it on a Streamlit dashboard with an AI assistant that explains the risk.

## Status

**Phase 1: Foundations** complete — repository setup and the live Binance connector (`src/ingestion/binance_connector.py`).

**Phase 2: Ingestion with Kafka** complete — Kafka 4.4.0 in Docker Compose (KRaft), five `orderbook.<coin>` topics, a reconnect-capable producer publishing raw snapshots, a background recorder (`recording.py start|status|stop`) and a preview consumer (`consumer_preview.py`).

- Phase 1 and Phase 2 documentation (run guides, walkthroughs, decisions, interview notes, domain notes) is kept locally in `MISC/` and is not pushed to GitHub.
- Full 10-phase plan: [docs/architecture/roadmap.md](docs/architecture/roadmap.md)

## Project rules

- Locked technology decisions and working rules are kept locally in `FREECODE.md` (gitignored).
- Phase documentation templates are kept locally in `MISC/templates.md` (gitignored).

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
| `docs/` | Architecture roadmap, report, paper |
| `MISC/` | Local-only phase documentation, planning notes and templates (never committed) |

## Git and GitHub

This folder is a Git repository on branch `main`, linked to [github.com/PranayGR/crypto-liquidity-monitor](https://github.com/PranayGR/crypto-liquidity-monitor).

First-time setup, after creating an **empty** repo on GitHub (no README, no .gitignore, no license):

```powershell
git remote add origin https://github.com/PranayGR/crypto-liquidity-monitor.git
git push -u origin main
```

After that, save each phase with:

```powershell
git add .
git commit -m "Phase N: short description"
git push
```

`.env`, `data/`, `.venv/`, `MISC/` and `FREECODE.md` are gitignored and must never be pushed. Full steps and push errors: see the local Phase 1 run guide at `MISC/phase-01-foundations/run-guide.md`.

## GitHub repository fields

| GitHub form field | Value to enter |
| --- | --- |
| Owner | `PranayGR` |
| Repository name | `crypto-liquidity-monitor` |
| Description | `Real-time crypto liquidity risk monitor: Binance order book -> Kafka -> Spark -> Delta Lake on MinIO -> liquidity metrics -> risk detection -> Streamlit dashboard with a RAG assistant.` |
| Visibility | `Public` (recommended for a portfolio project; `Private` is fine while it is unfinished) |
| Add README | **Off** (the repo already has one; turning it on makes the first push get rejected) |
| Add .gitignore | **None** (we have our own) |
| Choose a license | **None** for now (an added license also creates a commit and blocks the first push) |
| Default branch | `main` |

Set these later on the GitHub repo page after the first push:

| GitHub setting | Value |
| --- | --- |
| Topics | `data-engineering`, `kafka`, `apache-spark`, `delta-lake`, `minio`, `airflow`, `mlflow`, `streamlit`, `rag`, `binance`, `order-book`, `liquidity-risk`, `real-time-streaming` |
| Website | leave blank |

## Data

Five major pairs: BTC, ETH, SOL, BNB, XRP. Live recording keeps the top 20 order book levels, one snapshot per second. Historical data is about one year of trades and klines for the same coins. The lakehouse itself lives in MinIO (bronze, silver and gold buckets), not in this repository.

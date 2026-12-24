# Detailed roadmap: Real-Time Crypto Liquidity Risk Monitor

Plan: one phase per skill, code handed over one phase at a time.

## 1. Project goal

Stream live order book data from Binance, store it in a lakehouse, compute liquidity metrics, flag moments when liquidity is drying up, and show it on a live dashboard with an AI assistant that explains the risk.

## 2. Locked technology decisions

- Language: Python 3.11
- Environment: Windows 11 with Docker Desktop (WSL2), everything runs in containers
- Live source: Binance WebSocket order book depth streams
- Historical source: Binance public data dumps (trades and klines), one to two years
- Message broker: Apache Kafka
- Stream and batch processing: Apache Spark (PySpark), Structured Streaming for live
- Storage: Delta Lake tables on MinIO, an S3-compatible store running in Docker, on the local disk
- Lakehouse layers: bronze (raw), silver (cleaned), gold (metrics and features)
- Orchestration: Apache Airflow for batch jobs
- Modelling: scikit-learn, with MLflow to track experiments
- Dashboard: Streamlit
- AI assistant: RAG using a vector store (Chroma) and an LLM
- Version control: Git and GitHub, with the docs folder per phase

## 3. Data plan

- Coins: five major pairs, such as BTC, ETH, SOL, BNB, XRP
- Live recording: top twenty price levels, one snapshot per second, for all five coins, about one to two gigabytes a day
- Historical: about one year of trades and klines for the same coins
- Storage budget: the project lives on the D drive with about 100 gigabytes free, so it stays under 50 gigabytes at its peak. Data is stored as compressed Parquet inside Delta, and raw bronze files older than about a week are deleted. An external SSD is the overflow option.
- Start recording live data in Phase 2, so history builds up while we code the rest

## 4. Laptop limits

16 GB RAM means we run a single-broker Kafka and Spark in local mode, with limited memory per container. We never run every service at once. Each phase starts only what it needs.

## 5. Folder structure

One repository for the whole project. Every phase adds its code to the same folders and its documents to its own docs folder.

```text
crypto-liquidity-monitor/
  README.md
  docker-compose.yml
  .env.example
  .gitignore
  requirements.txt
  config/
    coins.yaml
    settings.yaml
  src/
    ingestion/        (Binance connector, Kafka producers)
    streaming/        (Spark streaming jobs)
    batch/            (historical download and ETL)
    metrics/          (spread, depth, slippage)
    models/           (risk detection, MLflow)
    app/              (Streamlit dashboard)
    rag/              (embeddings, retrieval, assistant)
    common/           (shared helpers, logging)
  airflow/
    dags/
  data/                (local only, never committed)
    raw/
    checkpoints/
  tests/
  notebooks/          (exploration)
  docs/
    phase-01-foundations/
      decisions.md
      walkthrough.md
      run-guide.md
      interview-notes.md
      domain-notes.md
    phase-02-kafka-ingestion/
    ...one folder per phase
    architecture/
    report/
    paper/
```

The lakehouse itself lives in MinIO, with bronze, silver and gold buckets, not inside the repo.

## 6. Phases

### Phase 1: Foundations

- Skill: Python, Docker, Git, reading an order book
- Do: set up the repo and folders, install Docker, connect to the Binance WebSocket, print live updates
- Output: working connector, repo structure, first four docs
- Done when: you can explain what an order book is and why a stream differs from an API call

### Phase 2: Ingestion with Kafka

- Skill: message brokers, producers, consumers
- Do: run Kafka in Docker, write a producer that publishes order book updates, add reconnect logic, start the long-running recording
- Output: live data flowing into Kafka topics, one per coin
- Done when: you can explain topics, partitions, and why Kafka buffers the feed

### Phase 3: Streaming into the lakehouse

- Skill: Spark Structured Streaming, Delta Lake, object storage
- Do: start MinIO, stream from Kafka into bronze Delta tables, then clean into silver
- Output: bronze and silver tables updating live
- Done when: you can explain the medallion layers and checkpointing

### Phase 4: Historical batch

- Skill: batch ETL, data quality, partitioning
- Do: download historical files, validate them, convert to partitioned Delta, merge with live data
- Output: about a year of clean history
- Done when: you can explain partitioning and how you handled bad or missing data

### Phase 5: Liquidity metrics

- Skill: feature engineering on streams and batch
- Do: compute spread, depth at one and five percent, order book imbalance, and slippage for a standard trade size, into gold tables
- Output: live and historical metric tables
- Done when: you can explain each metric and what a high value means

### Phase 6: Risk detection

- Skill: anomaly detection, model tracking, backtesting
- Do: build a rule baseline, then an Isolation Forest model, track runs in MLflow, test against past sharp drops
- Output: a liquidity risk score per coin per minute
- Done when: you can explain how you validated it and why it does not predict price

### Phase 7: Dashboard and alerts

- Skill: serving data, visualization
- Do: Streamlit dashboard reading gold tables, risk heatmap, live charts, alert rules
- Output: a live dashboard
- Done when: it updates live and you can explain where each number comes from

### Phase 8: RAG assistant

- Skill: embeddings, vector search, LLM integration
- Do: index metric summaries and a small knowledge base about liquidity, answer why a coin is risky now
- Output: a chat panel inside the app
- Done when: answers cite your data and you can explain how retrieval works

### Phase 9: Orchestration and packaging

- Skill: Airflow, Docker Compose, testing
- Do: schedule batch jobs, add data quality checks and basic tests, one command to start the stack
- Output: a reproducible pipeline
- Done when: someone else can run it from the readme

### Phase 10: Report, paper, and polish

- Skill: documentation and communication
- Do: clean the GitHub repo, architecture diagram, final project report, research paper draft, resume bullets
- Output: a finished, publishable project
- Done when: you can present it in five minutes

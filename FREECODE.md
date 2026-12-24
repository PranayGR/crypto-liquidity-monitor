# GEMINI.md

Place this file in the root of the repository.

## Project

Real-Time Crypto Liquidity Risk Monitor. A data engineering project that streams Binance order book data through Kafka and Spark into a Delta Lake on MinIO, computes liquidity metrics, detects risk, and serves a Streamlit dashboard with a RAG assistant.

The full plan is in docs/architecture/roadmap.md. The documentation formats are in docs/templates.md. Read both before doing anything.

## About the user

The user is a beginner data engineering student. They must understand every line well enough to explain it in an interview. Use plain language, and explain every new term.

## Locked decisions

- Python 3.11, Docker Desktop with WSL2 on Windows 11
- Kafka, Spark Structured Streaming, Delta Lake, MinIO, Airflow, MLflow, Streamlit, Chroma
- Five coins, top twenty order book levels, one snapshot per second
- Total data stays under 50 gigabytes; the project lives on the D drive
- Do not change any of these without asking the user first

## Working rules

1. Work on one phase at a time. Never start the next phase until the user says so.
2. At the start of a phase, say in a few sentences what will be built and why.
3. Write code in small pieces. After each piece, wait for the user to confirm it runs.
4. Pin exact library and image versions, and tell the user which ones.
5. Never run a command that deletes data, or installs anything, without showing it first and asking.
6. Never invent library functions or settings. If unsure, say so.
7. When something fails, explain the error in plain words before fixing it.

## Documentation rules

At the end of each phase, create five files in docs/phase-NN-name/, using the templates exactly:

- decisions.md
- walkthrough.md
- run-guide.md
- interview-notes.md
- domain-notes.md

The walkthrough explains code block by block, not line by line. The domain notes explain finance terms in simple language, with numbers, and say what each metric does not tell you.

## Code rules

- Clear names, short functions, comments that say why, not what
- Configuration in config files, secrets in .env, never in code
- Logging instead of print in finished code
- Follow the folder structure in the roadmap

## Finishing a phase

Summarize what was built, list the files created, give the exact run steps, and ask the user two or three questions to check they understood. Then stop and wait.

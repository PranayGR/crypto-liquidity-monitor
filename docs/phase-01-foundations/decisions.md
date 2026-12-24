# Phase 1 Decisions Log

**Phase name and number:** Phase 1, Foundations

## The problem

We need live order book data from a crypto exchange, a way to watch it arrive and check it is real, and one repository with a fixed folder layout that every later phase can add to. We must do this without breaking the locked decisions (Python 3.11, Binance WebSocket, five coins, top 20 levels, one snapshot per second).

## Options considered

| Option | Pros | Cons |
| --- | --- | --- |
| Binance WebSocket partial book depth stream (`btcusdt@depth20@1000ms`) | Free, no login, full top-20 snapshot every second, nothing to stitch together | About 1.3 KB per snapshot even when nothing changed; needs a stable connection |
| Binance WebSocket diff depth stream (`btcusdt@depth`) | Only sends what changed, smaller messages | Sends changes only, so you must buffer and merge them into a book yourself (more work, easy to get wrong) |
| Binance REST polling (`/api/v3/depth`) | Simple request/response | Too slow: it asks every few seconds and misses everything in between, plus rate limits |
| Paid data vendor | Clean, supported feed | Costs money and hides the streaming work we want to show |

| Option | Pros | Cons |
| --- | --- | --- |
| Project-local `.venv` inside the repo (chosen) | Self-contained, easy to delete and rebuild, matches what most tutorials do | One environment per project; not shared with other tools |
| Shared environment under `D:\AI Workspaces\Dependencies\dependencies\python\venvs\` | Reused across tools, one place to look | Not what the student asked for here; mixes this project's packages with the global policy |

## What we chose

- Binance WebSocket **partial book depth stream**: `btcusdt@depth20@1000ms` for Phase 1 (BTCUSDT only).
- Python **3.11.18** with a **project-local `.venv`** (at the student's request, instead of the shared dependency folder), pinned packages `websockets==17.4` and `PyYAML==6.0.5`.
- All connection settings in `config/settings.yaml`; the five coins in `config/coins.yaml`.
- `logging` instead of `print` for all output.
- Docker Desktop is **not installed yet**; the Phase 1 connector runs directly in Python, so the Docker install is deferred to the start of Phase 2 (when Kafka first needs it), pending the student's go-ahead.

## Why

- A WebSocket is pushed to us by Binance the moment there is a new snapshot; REST would make us ask, and we would miss changes between asks. A stream is the right tool for a feed that never ends.
- The partial depth stream hands us a complete, ready-made top-20 book every second. That matches the data plan ("top twenty price levels, one snapshot per second") exactly, and keeps Phase 1 from turning into a diff-merge exercise before Kafka even exists.
- Settings live in YAML so the coin or depth can change without editing code, and so later phases read the same file.
- Logging gives timestamps and levels for free and can later be redirected to files; `print` cannot.
- Pinned versions mean a package releasing a breaking change tomorrow cannot silently break this repo.
- The project-local `.venv` keeps this project's environment inside the repo folder (gitignored) as the student asked; the exception was recorded in Freecode's dependency log.

## Trade-offs

- We send and store the whole snapshot every second instead of only changes, so raw volume is a bit higher (about 115 MB per coin per day if every snapshot is ~1.3 KB). That is well inside the 50 GB budget and is compressed later in Delta.
- No automatic reconnect in Phase 1: if the connection drops, the script logs a warning and exits. Reconnect logic is Phase 2.
- Only BTCUSDT is streamed in Phase 1; the other four coins join in Phase 2 when topics exist.
- No Docker container yet, so the connector runs on Windows directly; containerising is a Phase 2+ concern.

## What could go wrong, and how we would notice

| What could go wrong | How we would notice |
| --- | --- |
| Binance changes the snapshot format (renames `bids`, `asks` or `lastUpdateId`) | `KeyError` in `summarize`, logged the moment the first bad snapshot arrives |
| Network, VPN or region block stops the connection | A `ConnectionClosed` warning or a connection timeout at startup |
| `config/settings.yaml` is edited with a typo or broken indentation | `yaml.YAMLError` at startup, or `KeyError` on a missing key |
| Package upgrade breaks an import | Caught by pinned versions; an unpinned upgrade would show as `ImportError` at startup |
| Spread prints as `0.00999999999476131` | Not a failure: binary floating point. We will round for display in the dashboard phase |

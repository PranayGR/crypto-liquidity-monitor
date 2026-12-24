# Phase 1 Run Guide

**Phase name and number:** Phase 1, Foundations

## What you need before starting

- Windows 11 with PowerShell, internet connection
- Python **3.11.18** (the project's `.venv` was created from our uv-managed CPython 3.11.18; you do not need to install Python again)
- Git 2.56 (already installed)
- Earlier phases done: none — this is the first
- **Not needed in Phase 1:** Docker Desktop (it is not installed on this PC yet; it is only needed from Phase 2). Kafka, Spark, MinIO are not used yet.

## Setup steps

Run all commands from the repository root:

```powershell
cd "D:\AI Workspaces\FreeCode Workspace\crypto-liquidity-monitor"
```

1. The virtual environment is already created at `.venv`. To check it:
   ```powershell
   .\.venv\Scripts\python.exe --version
   ```
   Expected: `Python 3.11.18`

   (If you ever need to rebuild it from scratch, delete the `.venv` folder and run:
   `uv venv --seed --python "D:\AI Workspaces\Dependencies\dependencies\python\uv\python\cpython-3.11.18-windows-x86_64-none\python.exe" .venv`)

2. The packages are already installed. To confirm:
   ```powershell
   .\.venv\Scripts\python.exe -c "import websockets, yaml; print(websockets.__version__, yaml.__version__)"
   ```
   Expected: `17.4 6.0.5`

   (To reinstall them: `.\.venv\Scripts\python.exe -m pip install -r requirements.txt`)

3. Check the settings file `config/settings.yaml`: `ws_base_url: wss://stream.binance.com:9443`, `depth_levels: 20`, `snapshot_interval_ms: 1000`, `phase1_symbol: BTCUSDT`.

## How to run it

1. Make sure you are in the repository root (`cd "D:\AI Workspaces\FreeCode Workspace\crypto-liquidity-monitor"`).
2. Run the connector:
   ```powershell
   .\.venv\Scripts\python.exe src\ingestion\binance_connector.py
   ```
   (Equally fine: activate first with `.\.venv\Scripts\Activate.ps1`, then `python src\ingestion\binance_connector.py`.)
3. Watch the lines arrive, then press **Ctrl+C** to stop.

## What you should see if it worked

```
23:49:40 INFO __main__: Connecting to wss://stream.binance.com:9443/ws/btcusdt@depth20@1000ms
23:49:42 INFO __main__: Connected. Waiting for snapshots (Ctrl+C to stop)...
23:49:43 INFO __main__: BTCUSDT {'update_id': 106002160775, 'best_bid': 48988.62, 'best_ask': 48988.63, 'spread': 0.00999999999476131, 'bid_levels': 20, 'ask_levels': 20}
```

- The URL line, then "Connected" about two seconds later.
- **About one `BTCUSDT {...}` line per second**, each with `bid_levels: 20` and `ask_levels: 20`.
- `best_bid` and `best_ask` close together (they move as the market moves), `spread` around `0.01` for BTC.
- Pressing Ctrl+C prints `Stopped by user.`

## Common errors and their fixes

| Error you see | What it means | Fix |
| --- | --- | --- |
| `ModuleNotFoundError: No module named 'websockets'` | You ran the system Python, not the project's `.venv` | Use `.\.venv\Scripts\python.exe src\ingestion\binance_connector.py` |
| `FileNotFoundError: ... config\settings.yaml` | You are not in the repository root, so the relative path is wrong (normally the path is built from the script location, but a moved script also causes this) | `cd` to the repository root and run from there; do not move `binance_connector.py` out of `src\ingestion\` |
| `...Activate.ps1 cannot be loaded because running scripts is disabled` | PowerShell execution policy blocks the activate script | Skip activation and call `.\.venv\Scripts\python.exe` directly, or run `.\.venv\Scripts\Activate.ps1` in a terminal allowed to run scripts. Never change policy just for this |
| `TimeoutError` / `ConnectionClosed` / SSL errors on connect | No internet, a VPN or firewall is blocking `stream.binance.com`, or Binance is unreachable from your network | Check internet, turn VPN off/on, wait retry; try `Test-NetConnection stream.binance.com -Port 443` |
| `yaml.YAMLError` or `KeyError: 'binance'` on startup | `config/settings.yaml` has a typo or wrong indentation | Re-check indentation (two spaces), keep `binance:` with the four keys under it |
| `KeyError: 'bids'` / `'asks'` / `'lastUpdateId'` | Binance changed the message format, or the URL is not a depth stream | Check the URL in the log starts with `wss://stream.binance.com:9443/ws/btcusdt@depth20@1000ms` |
| Log shows a few snapshots then stops with `Connection closed` | Network blip or Binance dropped the connection | Rerun the script; automatic reconnect arrives in Phase 2 |

## How to stop and clean up

- **Stop:** press **Ctrl+C** in the terminal. The script logs `Stopped by user.` and exits.
- **Files written:** none — the connector only logs to the screen. Nothing goes into `data/`.
- **Containers:** none running (Docker is not used in Phase 1).
- **What can be deleted safely:** `.venv` can be recreated with the command above; nothing in the repo needs cleaning.
- **Save your work (optional, Git):**
  ```powershell
  git add .
  git commit -m "Phase 1: repo skeleton and Binance WebSocket connector"
  ```

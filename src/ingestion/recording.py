"""Phase 2: start, check, and stop the long-running order book recorder.

Run from the project root:
    .venv\\Scripts\\python.exe src\\ingestion\\recording.py start
    .venv\\Scripts\\python.exe src\\ingestion\\recording.py status
    .venv\\Scripts\\python.exe src\\ingestion\\recording.py stop

The recorder runs kafka_producer.py in the background (no window), writes its
log to logs\\producer.log, and remembers its process id in logs\\producer.pid.
"""

import os
import subprocess
import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
PYTHON = PROJECT_ROOT / ".venv" / "Scripts" / "python.exe"
PRODUCER = PROJECT_ROOT / "src" / "ingestion" / "kafka_producer.py"
LOG_DIR = PROJECT_ROOT / "logs"
LOG_FILE = LOG_DIR / "producer.log"
PID_FILE = LOG_DIR / "producer.pid"
STOP_FILE = LOG_DIR / "STOP"

# Windows process creation flags: no console window, own process group.
DETACHED_PROCESS = 0x00000008
CREATE_NEW_PROCESS_GROUP = 0x00000200


def is_running(pid: int) -> bool:
    """Return True if a process with this PID exists (Windows tasklist)."""
    result = subprocess.run(
        ["tasklist", "/FI", f"PID eq {pid}", "/NH"],
        capture_output=True,
        text=True,
    )
    return str(pid) in result.stdout


def read_pid() -> int | None:
    """Return the recorder PID from producer.pid, or None if it is not running."""
    if not PID_FILE.exists():
        return None
    try:
        pid = int(PID_FILE.read_text(encoding="utf-8").strip())
    except ValueError:
        return None
    if is_running(pid):
        return pid
    PID_FILE.unlink(missing_ok=True)
    return None


def tail_log(lines: int = 5) -> list[str]:
    """Return the last few lines of the log without reading the whole file."""
    if not LOG_FILE.exists():
        return []
    with open(LOG_FILE, "rb") as file:
        file.seek(0, os.SEEK_END)
        size = file.tell()
        file.seek(max(0, size - 4096))
        text = file.read().decode("utf-8", errors="replace")
    return text.splitlines()[-lines:]


def start() -> None:
    pid = read_pid()
    if pid:
        print(f"Recorder is already running (PID {pid}). Log: {LOG_FILE}")
        return
    LOG_DIR.mkdir(exist_ok=True)
    STOP_FILE.unlink(missing_ok=True)
    with open(LOG_FILE, "a", encoding="utf-8") as log:
        process = subprocess.Popen(
            [str(PYTHON), str(PRODUCER)],
            cwd=str(PROJECT_ROOT),
            stdout=log,
            stderr=subprocess.STDOUT,
            stdin=subprocess.DEVNULL,
            creationflags=DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP,
        )
    PID_FILE.write_text(str(process.pid), encoding="utf-8")
    print(f"Recorder started (PID {process.pid}). Log: {LOG_FILE}")
    print("Run 'recording.py status' in a few seconds to see the first lines.")


def status() -> None:
    pid = read_pid()
    if pid:
        print(f"Recorder is running (PID {pid}).")
    else:
        print("Recorder is NOT running.")
        if not PID_FILE.exists():
            print("(No logs\\producer.pid file, so it was never started or was stopped.)")
        else:
            print("(PID file is stale; cleaned it up.)")
    lines = tail_log()
    if lines:
        print(f"Last log lines ({LOG_FILE}):")
        for line in lines:
            print("  " + line)


def stop() -> None:
    pid = read_pid()
    if not pid:
        print("Recorder is not running.")
        return
    STOP_FILE.write_text("stop\n", encoding="utf-8")
    print(f"Asked recorder (PID {pid}) to stop gracefully...")
    for _ in range(30):
        time.sleep(0.5)
        if not is_running(pid):
            PID_FILE.unlink(missing_ok=True)
            STOP_FILE.unlink(missing_ok=True)
            print("Recorder stopped cleanly. Last log lines:")
            for line in tail_log(3):
                print("  " + line)
            return
    print("Recorder did not stop in 15 s; forcing it to stop.")
    subprocess.run(["taskkill", "/PID", str(pid), "/F"], capture_output=True)
    PID_FILE.unlink(missing_ok=True)
    STOP_FILE.unlink(missing_ok=True)


def main() -> None:
    if len(sys.argv) != 2 or sys.argv[1] not in {"start", "status", "stop"}:
        print("Usage: python src/ingestion/recording.py start|status|stop")
        sys.exit(1)
    command = sys.argv[1]
    if command == "start":
        start()
    elif command == "status":
        status()
    else:
        stop()


if __name__ == "__main__":
    main()

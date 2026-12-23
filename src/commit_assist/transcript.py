import json
import os
import time
from datetime import datetime
from pathlib import Path


def default_dir() -> Path:
    base = os.environ.get("XDG_STATE_HOME") or Path.home() / ".local" / "state"
    return Path(base) / "commit-assist" / "transcripts"

class Transcript:
    """Append-only JSON Lines log of one run. Callable: transcript("event", key=value)."""

    def __init__(self, directory: Path | None = None):
        self.directory = directory or default_dir()
        self.directory.mkdir(parents=True, exist_ok=True)
        self.path = self.directory / f"{datetime.now():%Y%m%dT%H%M%S-%f}.jsonl"

    def __call__(self, event: str, **data) -> None:
        record = {"t": round(time.time(), 3), "event": event, **data}
        with self.path.open("a") as f:
            f.write(json.dumps(record) + "\n")
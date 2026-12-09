"""Shared helpers for the hard limits. No agent may edit this folder."""
import json, time
from pathlib import Path

TEAM = Path(__file__).resolve().parents[1]

def rules(path=None):
    """Read the machine lines (KEY: value) from rules.md."""
    out = {}
    for line in Path(path or TEAM / "rules.md").read_text().splitlines():
        if ":" in line and line.split(":", 1)[0].isupper() and " " not in line.split(":", 1)[0]:
            k, v = line.split(":", 1); out[k] = v.strip()
    return out

def trace(event, **data):
    """Append one line to trace.log. Never raises: a logging failure must not hide a check result."""
    try:
        with open(TEAM / "trace.log", "a") as f:
            f.write(json.dumps({"t": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "event": event, **data}) + "\n")
    except OSError:
        pass

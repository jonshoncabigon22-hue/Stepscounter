"""Runs after EVERY tool call (PostToolUse hook): logs what was loaded, called and changed."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import trace
try:
    ev = json.loads(sys.stdin.read())
    inp = ev.get("tool_input") or {}
    target = inp.get("file_path") or inp.get("path") or inp.get("command") or inp.get("url") or inp.get("query") or ""
    kind = {"Read": "loaded", "Glob": "loaded", "Grep": "loaded", "WebFetch": "loaded", "WebSearch": "loaded",
            "Write": "changed", "Edit": "changed", "MultiEdit": "changed"}.get(ev.get("tool_name"), "called")
    trace(kind, tool=ev.get("tool_name"), agent=ev.get("agent_type") or "main", target=str(target)[:300])
except Exception:
    pass

"""Morning brief. Usage: python3 agent-team/hard_limits/brief.py
Built only from trace.log, job status and lessons.md, so every line has a source."""
import json, re, sys, time
from datetime import datetime, timedelta
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import TEAM

since = datetime.now().astimezone() - timedelta(hours=24)
done, failed, waiting = [], [], []
for line in (TEAM / "trace.log").read_text().splitlines() if (TEAM / "trace.log").exists() else []:
    try:
        e = json.loads(line); t = datetime.strptime(e["t"], "%Y-%m-%dT%H:%M:%S%z")
    except (ValueError, KeyError): continue
    if t < since: continue
    if e["event"] == "check_passed": done.append(f"{e['job']}: passed check `{e['check']}`")
    if e["event"] == "check_failed": failed.append(f"{e['job']}: `{e['check']}` failed: " + " | ".join(e.get("errors", [])))
    if e["event"] == "loop_stopped": failed.append(f"{e['job']}: {e['step']} stopped: {e['reason']}")
for st in sorted(TEAM.glob("jobs/*/status.json")):
    s = json.loads(st.read_text())
    if s.get("waiting_for_yes"): waiting.append(f"{st.parent.name}: {s['waiting_for_yes']}")
lessons = []
if (TEAM / "lessons.md").exists():
    for block in (TEAM / "lessons.md").read_text().split("\n## ")[1:]:
        m = re.match(r"(\d{4}-\d{2}-\d{2})", block)
        if m and m.group(1) >= since.strftime("%Y-%m-%d"): lessons.append(block.splitlines()[0])
paused = (TEAM / "PAUSED").exists() and "PAUSED: yes" in (TEAM / "PAUSED").read_text()
sec = lambda title, xs: f"**{title}**\n" + ("\n".join(f"- {x}" for x in xs) if xs else "- none") + "\n"
print(f"# Morning brief {time.strftime('%Y-%m-%d')}\n")
if paused: print("**TEAM IS PAUSED:** " + (TEAM / "PAUSED").read_text().split("reason:", 1)[-1].strip() + "\n")
print(sec("Done (with the check behind it)", done) + sec("Failed and why", failed)
      + sec("Waiting for your yes", waiting) + sec("Lessons filed overnight", lessons))

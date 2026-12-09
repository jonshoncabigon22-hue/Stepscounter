"""Start a job. Usage: python3 agent-team/hard_limits/new_job.py <JOB_ID> "<goal in one line>" """
import json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import TEAM, trace
if len(sys.argv) != 3 or not re.fullmatch(r"[A-Za-z0-9-]+", sys.argv[1]): print(__doc__); sys.exit(2)
job = TEAM / "jobs" / sys.argv[1]
if job.exists(): print("job already exists"); sys.exit(1)
(job / "draft").mkdir(parents=True)
(job / "goal.md").write_text(f"# Goal\n{sys.argv[2]}\n")
(job / "status.json").write_text(json.dumps({"job": sys.argv[1], "steps": {s: "pending" for s in
    ["research", "plan", "make", "gate_review", "review", "gate_send", "operate"]}, "frozen": [], "waiting_for_yes": ""}, indent=1))
trace("job_created", job=sys.argv[1])
print(f"created {job}")

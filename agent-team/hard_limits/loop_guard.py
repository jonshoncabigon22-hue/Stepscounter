"""Every loop gets 3 exits: 5 attempts, the same result twice, or 20 minutes.
Usage: python3 agent-team/hard_limits/loop_guard.py <job_folder> <step> <file_with_result>
Exit 0 = may try again. Exit 3 = STOP (team pauses, you get told why)."""
import hashlib, json, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import TEAM, trace

MAX_ATTEMPTS, MAX_SECONDS = 5, 20 * 60

def record(job, step, result, now=None):
    now = time.time() if now is None else now
    p = Path(job) / "loops.json"
    data = json.loads(p.read_text()) if p.exists() else {}
    s = data.setdefault(step, {"started": now, "results": []})
    h = hashlib.sha256(result.encode()).hexdigest()
    same = bool(s["results"]) and s["results"][-1] == h
    s["results"].append(h)
    p.write_text(json.dumps(data, indent=1))
    if same: return "same result twice"
    if len(s["results"]) >= MAX_ATTEMPTS: return f"{MAX_ATTEMPTS} attempts used"
    if now - s["started"] > MAX_SECONDS: return "over 20 minutes"
    return None

if __name__ == "__main__":
    if len(sys.argv) != 4: print(__doc__); sys.exit(2)
    job = Path(sys.argv[1]).resolve()
    stop = record(job, sys.argv[2], Path(sys.argv[3]).read_text())
    if stop:
        trace("loop_stopped", job=job.name, step=sys.argv[2], reason=stop)
        (TEAM / "PAUSED").write_text(f"PAUSED: yes\nreason: {sys.argv[2]} on {job.name} stopped: {stop}\n")
        print(f"STOP: {stop}. Team paused."); sys.exit(3)
    print("may try again")

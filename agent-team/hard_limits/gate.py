"""The gate. Plain code, no model. Usage:
  python3 agent-team/hard_limits/gate.py <job_folder> review   (before Reviewer sees the draft)
  python3 agent-team/hard_limits/gate.py <job_folder> send     (before anything leaves the system)
Exit 0 = PASSED. Exit 1 = FAILED (a 'send' failure also pauses the whole team)."""
import csv, hashlib, io, json, posixpath, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import TEAM, rules, trace

HEADER = ["item", "description", "qty", "unit", "unit_price_php", "amount_php", "source"]

def _num(s):
    try: return float(str(s).replace(",", ""))
    except ValueError: return None

def research_facts(job, errs):
    p = job / "research.md"
    if not p.exists():
        errs.append(("research.md exists", "missing")); return {}
    facts = {}
    for line in p.read_text().splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) == 4 and re.fullmatch(r"F\d+", cells[0]):
            fid, fact, value, source = cells
            if not source or source.upper().startswith("GUESS"):
                errs.append((f"fact {fid} has a source", f"source is '{source or 'empty'}'"))
            else:
                facts[fid] = _num(value)
    return facts

def check_format_and_sources(job, errs):
    drafts = sorted((job / "draft").glob("*.csv")) if (job / "draft").exists() else []
    if len(drafts) != 1:
        errs.append(("exactly one draft CSV in draft/", f"{len(drafts)} found")); return
    d = drafts[0]
    if not re.fullmatch(rf"BOM_{re.escape(job.name)}_r\d+\.csv", d.name):
        errs.append((f"file named BOM_{job.name}_r<N>.csv", d.name))
    rows = list(csv.reader(io.StringIO(d.read_text())))
    if not rows or rows[0] != HEADER:
        errs.append((f"header {','.join(HEADER)}", ",".join(rows[0]) if rows else "empty file")); return
    facts = research_facts(job, errs)
    last = 0
    for n, r in enumerate(rows[1:], start=2):
        if len(r) != 7:
            errs.append((f"line {n}: 7 columns", f"{len(r)} columns")); continue
        item, _, qty, unit, price, amount, src = r
        it, q, p, a = _num(item), _num(qty), _num(price), _num(amount)
        if it is None or it <= last: errs.append((f"line {n}: item numbers increasing", item))
        else: last = it
        if q is None or q <= 0: errs.append((f"line {n}: qty > 0", qty))
        if not unit.strip(): errs.append((f"line {n}: unit filled in", "empty"))
        if p is None or a is None: errs.append((f"line {n}: numeric price and amount", f"{price} / {amount}")); continue
        if q is not None and abs(q * p - a) > 0.01: errs.append((f"line {n}: amount = qty x price = {q*p:.2f}", amount))
        if src not in facts:
            errs.append((f"line {n}: source is a fact id from research.md that has a source", src or "empty"))
        elif facts[src] is None or abs(facts[src] - p) > 0.001:
            errs.append((f"line {n}: price equals research fact {src} = {facts[src]}", price))

def check_review(job, errs):
    p = job / "review.md"
    lines = [l.strip() for l in p.read_text().splitlines() if l.strip()] if p.exists() else []
    if not lines or lines[-1] != "APPROVED":
        errs.append(("review.md ends with the line APPROVED", lines[-1] if lines else "no review"))

def check_outbox(job, rules_path, errs):
    out = job / "outbox"
    try: m = json.loads((out / "manifest.json").read_text())
    except (OSError, ValueError) as e:
        errs.append(("outbox/manifest.json readable", str(e))); return
    r = rules(rules_path)
    folder = r.get("ALLOWED_FOLDER", "").strip("/")
    dest = posixpath.normpath(str(m.get("destination", "")))
    if not folder or not (dest == folder or dest.startswith(folder + "/")):
        errs.append((f"destination inside {folder or '(no folder set)'}", m.get("destination")))
    allowed = {c.strip().lower() for c in r.get("ALLOWED_CONTACTS", "").split(",") if "@" in c}
    for rcp in m.get("recipients", []):
        if rcp.lower() not in allowed: errs.append(("recipient in ALLOWED_CONTACTS", rcp))
    sig = out / "APPROVED_BY_ME.txt"
    signed = sig.read_text() if sig.exists() else ""
    for name in m.get("files", []):
        f = (out / name).resolve()
        if out.resolve() not in f.parents or not f.exists():
            errs.append(("listed file exists inside outbox/", name)); continue
        h = hashlib.sha256(f.read_bytes()).hexdigest()
        if f"yes {name} {h}" not in signed:
            errs.append((f"your signed yes for this exact version of {name}", "no matching yes (missing, or file changed after yes)"))

def check(job, stage, rules_path=None):
    job, errs = Path(job), []
    check_format_and_sources(job, errs)
    if stage == "send":
        check_review(job, errs); check_outbox(job, rules_path, errs)
    return errs

def freeze(job, stage):
    """A step that passes gets frozen: the guard then refuses any change to these files."""
    st = job / "status.json"
    s = json.loads(st.read_text()) if st.exists() else {"job": job.name, "steps": {}, "frozen": []}
    files = list((job / "draft").glob("*.csv")) + [job / "research.md"]
    if stage == "send": files += [job / "review.md"] + [f for f in (job / "outbox").iterdir()]
    for f in files:
        rel = f.relative_to(TEAM.parent).as_posix()
        if rel not in s["frozen"]: s["frozen"].append(rel)
    s.setdefault("steps", {})["gate_" + stage] = "passed"
    if stage == "send": s["waiting_for_yes"] = ""
    st.write_text(json.dumps(s, indent=1))

def main():
    if len(sys.argv) != 3 or sys.argv[2] not in ("review", "send"):
        print(__doc__); sys.exit(2)
    job, stage = Path(sys.argv[1]).resolve(), sys.argv[2]
    errs = check(job, stage)
    pf = TEAM / "PAUSED"
    if stage == "send" and pf.exists() and "PAUSED: yes" in pf.read_text():
        errs.insert(0, ("team not paused", pf.read_text().strip().replace("\n", " ")))
    name = f"gate.{stage}"
    if not errs:
        freeze(job, stage)
        trace("check_passed", check=name, job=job.name); print(f"PASSED {name} {job.name}"); return
    tried = ""
    lp = job / "loops.json"
    if lp.exists():
        tried = "; ".join(f"{s}: {len(v['results'])} attempt(s)" for s, v in json.loads(lp.read_text()).items())
    print(f"FAILED   {name} on job {job.name}")
    for exp, saw in errs: print(f"EXPECTED {exp}\nSAW      {saw}")
    print(f"TRIED    {tried or 'first attempt'}")
    trace("check_failed", check=name, job=job.name, errors=[f"expected {e}; saw {s}" for e, s in errs])
    if stage == "send":
        (TEAM / "PAUSED").write_text(f"PAUSED: yes\nreason: {name} failed on {job.name}\n")
        print("TEAM PAUSED. Nothing was sent. Tell Claude 'resume' after you have looked.")
    sys.exit(1)

if __name__ == "__main__":
    main()

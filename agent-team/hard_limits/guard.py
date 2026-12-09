"""Runs before EVERY tool call (Claude Code PreToolUse hook). Plain code, not a model.
deny = blocked. ask = you must click allow yourself. silent = allowed.
If this script is fed something it does not understand, it blocks (fails closed)."""
import json, os, re, sys
from pathlib import Path

def out(decision, reason):
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse",
          "permissionDecision": decision, "permissionDecisionReason": reason}}))
    sys.exit(0)

DELETE = re.compile(r"(^|[\s;&|(])(rm|rmdir|unlink|shred|trash)\s|find\s.*-delete|git\s+(clean|reset\s+--hard)|truncate\s")
SEND = re.compile(r"sendmail|\bmail\s|\bmutt\b|smtp|curl\s.*(-X\s*(POST|PUT|DELETE)|--data|\s-d\s|\s-F\s)|\bgh\s+(api|pr|issue|release)|\bscp\s|\brsync\s.*:")
FORCE = re.compile(r"git\s+push\s.*(--force|-f\b)")
PROTECTED_WORDS = re.compile(r"hard_limits|rules\.md|\.claude/|APPROVED_BY_ME|PAUSED")
WRITE_OPS = re.compile(r">|\btee\b|sed\s+-i|\bmv\b|\bcp\b|\bchmod\b|\bln\b|python3?\s+-c")

# The single file (or folder) each agent may write.
ROLE_WRITES = {
    "researcher": r"agent-team/jobs/[^/]+/research\.md",
    "planner":    r"agent-team/jobs/[^/]+/plan\.md",
    "maker":      r"agent-team/jobs/[^/]+/(draft/[^/]+|maker_notes\.md)",
    "reviewer":   r"agent-team/jobs/[^/]+/review\.md",
    "operator":   r"agent-team/jobs/[^/]+/outbox/(?!APPROVED_BY_ME)[^/]+",
}

def main():
    ev = json.loads(sys.stdin.read())
    tool, inp = ev["tool_name"], ev.get("tool_input") or {}
    agent = (ev.get("agent_type") or ev.get("subagent_type") or "").lower()
    proj = Path(os.environ.get("CLAUDE_PROJECT_DIR") or ev.get("cwd") or ".").resolve()
    team = proj / "agent-team"
    paused = (team / "PAUSED").exists() and "PAUSED: yes" in (team / "PAUSED").read_text()

    if tool == "Bash":
        cmd = inp.get("command", "")
        if DELETE.search(cmd): out("deny", "Rule: never delete files.")
        if SEND.search(cmd): out("deny", "Rule: nothing is sent or published by the team. You send it yourself.")
        if FORCE.search(cmd): out("deny", "Rule: no force-push.")
        if PROTECTED_WORDS.search(cmd) and WRITE_OPS.search(cmd):
            out("ask", "This touches the rules, the hard limits or your signature. Only you can allow it.")
        if agent and agent != "operator": out("deny", f"{agent} has no shell.")
        if agent == "operator" and not cmd.strip().startswith("python3 agent-team/hard_limits/"):
            out("deny", "Operator may only run the hard-limit scripts.")
        return

    path = inp.get("file_path") or inp.get("notebook_path") or inp.get("path")
    if not path: return
    p = Path(path) if os.path.isabs(path) else proj / path
    p = p.resolve()
    rel = p.relative_to(proj).as_posix() if p == proj or proj in p.parents else None

    if tool in ("Read", "Grep", "Glob"):
        if agent == "reviewer" and rel and "maker_notes" in rel:
            out("deny", "Reviewer never reads the Maker's notes.")
        return

    if tool in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
        if rel is None: out("deny", "Writing outside the project folder is not allowed.")
        if p.name == "APPROVED_BY_ME.txt": out("ask", "This is YOUR signature (a 'yes'). Only allow it if you said yes.")
        if rel.startswith(("agent-team/hard_limits/", ".claude/")) or rel in ("agent-team/rules.md", "agent-team/PAUSED"):
            if agent: out("deny", "No agent can edit the rules, the hard limits or the pause switch.")
            out("ask", "This changes the rules, the hard limits or the pause switch. Only you can allow it.")
        if paused and rel.startswith("agent-team/jobs/"): out("deny", "The team is PAUSED. Nothing changes until you say resume.")
        m = re.match(r"agent-team/jobs/([^/]+)/", rel)
        if m:
            st = team / "jobs" / m.group(1) / "status.json"
            if st.exists() and rel in json.loads(st.read_text()).get("frozen", []):
                out("deny", "This step passed and is frozen. Only a failed step reruns.")
        if agent:
            pat = ROLE_WRITES.get(agent)
            if not pat or not re.fullmatch(pat, rel): out("deny", f"{agent} may only write its own file.")

if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as e:  # fail closed
        print(f"guard could not check this call ({e!r}); blocked to be safe.", file=sys.stderr)
        sys.exit(2)

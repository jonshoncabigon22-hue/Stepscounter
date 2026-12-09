# Map — where things live

| Thing | Where | Who may change it |
|---|---|---|
| Your rules (plain English and machine lines) | `agent-team/rules.md` | You only |
| The 5 agent cards | `.claude/agents/*.md` (Claude Code only applies tool limits to agents stored here) | You only |
| Workflow (who runs when) | `agent-team/workflow.md` | You only |
| Hard limits (plain code checks) | `agent-team/hard_limits/` | You only |
| Guard on every tool call | `agent-team/hard_limits/guard.py`, wired in `.claude/settings.json` | You only |
| Memory between runs | `agent-team/state.md` | Claude (orchestrator) |
| Log of every call | `agent-team/trace.log` | Written automatically |
| Lessons | `agent-team/lessons.md` | Claude, you approve |
| One folder per job | `agent-team/jobs/<ID>/` | Each agent writes only its own file |
| Pause switch | `agent-team/PAUSED` | Checks set it. Only you clear it |

Inside a job: `goal.md` → `research.md` (Researcher) + `plan.md` (Planner) → `draft/BOM_<ID>_r<N>.csv` + `maker_notes.md` (Maker) → `review.md` (Reviewer) → `outbox/` (Operator) → `outbox/APPROVED_BY_ME.txt` (you).

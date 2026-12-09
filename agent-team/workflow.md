# Workflow — instructions for Claude, the orchestrator

Read `rules.md`, `state.md` and `lessons.md` first. If `PAUSED` says `PAUSED: yes`, stop and tell the user why.

1. **Start**: `python3 agent-team/hard_limits/new_job.py <ID> "<goal>"`
2. **Researcher and Planner IN PARALLEL** (two Agent calls in one message: `researcher`, `planner`).
3. **Maker**, only after both have written their files.
4. **Gate (review)**: `python3 agent-team/hard_limits/gate.py agent-team/jobs/<ID> review`
   - FAILED → `python3 agent-team/hard_limits/loop_guard.py agent-team/jobs/<ID> make <file holding the gate output>`.
     Exit 0: rerun ONLY Maker, giving it the FAILED/EXPECTED/SAW lines. Exit 3: stop and tell the user.
   - PASSED → draft and research are frozen.
5. **Reviewer**, a fresh agent that is never given Maker's notes or reasoning, only the job ID.
   - Last line `REJECTED ...` → loop_guard on step `review`, then rerun Maker with the review text only.
   - Last line `APPROVED` → continue.
6. **Operator** builds `outbox/` and `manifest.json`. Then set `status.json` → `waiting_for_yes: "<what and to whom>"` and tell the user.
7. **The user says `yes <ID>`** in chat → write `outbox/APPROVED_BY_ME.txt` with one line per file: `yes <file> <sha256>`. The user clicks Allow on that write. Never write it without their "yes" in this chat.
8. **Gate (send)**: `python3 agent-team/hard_limits/gate.py agent-team/jobs/<ID> send`. PASSED → tell the user the file is ready for them to send. FAILED → the team is paused; show FAILED/EXPECTED/SAW/TRIED.
9. Update `state.md`. After any failure, add an entry to `lessons.md` and propose a check, not a longer prompt.

Never say "done" without naming the check that passed (it is in `trace.log`).
Who decides: a note or draft ships when the checks are green. Shared files and rules need checks, a trace and the user's Allow. Sending, deleting, paying and publishing: the user does it, and no score replaces that.

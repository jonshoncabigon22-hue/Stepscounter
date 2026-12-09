# START HERE

You don't write code. You talk to Claude in this project and say things like:

| You say | What happens |
|---|---|
| `New job J002: BOM for 2-storey house, plans in Projects/J002/plans.pdf` | The 5 agents run the workflow in `workflow.md` |
| `yes J002` | Your signature is written (you click Allow on a prompt). Then the final gate runs |
| `brief` | You get the morning brief now |
| `resume` | Clears a pause after you've read why it paused |
| `change rule: ...` | Claude edits `rules.md`. You click Allow |
| `show lessons` | Reads `lessons.md` |

**The team never sends anything.** At the end, a checked, signed file waits in `jobs/<id>/outbox/`, and you send it yourself.

The 5 things you filled in first: see `rules.md` sections 1–5.

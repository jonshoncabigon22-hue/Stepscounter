# Lessons

After every failure: which layer owns it (environment / proof / handoffs), and the fix filed there.
Never fixed by a longer prompt. Each important rule is written twice: once as guidance (an agent card) and once as a check (hard_limits/).

Format:
## YYYY-MM-DD — short title
- What failed: ...
- Layer: environment | proof | handoffs
- Fix: read-only tool / never-list line / permission removed / new check / same-result-twice exit / new split
- Guidance at: ...   Check at: ...

## 2026-12-09 — Starting lessons (from your answer 4)
- What failed: earlier AI invented prices, forgot decisions, said "done" falsely.
- Layer: proof + environment
- Fix: new checks. Every BOM price must equal a sourced fact in research.md. Memory lives in state.md. "Done" only counts with a passed check in trace.log.
- Guidance at: maker.md, researcher.md   Check at: gate.py (check_format_and_sources), brief.py

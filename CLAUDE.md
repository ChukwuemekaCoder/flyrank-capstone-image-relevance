# Project rules

FlyRank backend capstone: match images to blog posts by meaning, and refuse bad matches with a reason.
Read `docs/DESIGN.md` before changing behavior. If the code needs to differ from it, update the design in the same change and say so.

## Hard rules
- **Claude: never run `git commit` or `git push`.** End each piece of work with the files to stage and a suggested message.
- **GitHub Copilot may run `git commit` and `git push`** when the owner asks it to. It commits only the files the owner names or has staged, never `.env`, and never force-pushes.
- **Never read, print or copy `.env`.** Settings are documented in `.env.example`.
- **$0 only.** Nothing that asks for a credit card.
- **Never trust model output.** Validate it with Pydantic; retry or flag failures.
- **Never invent results.** `EVIDENCE.md` and `METRICS.md` hold only pasted output or numbers from a command that was run.
- Never tune thresholds on the posts used to report precision.

## Code
- Python 3.12, FastAPI, PostgreSQL. HTTP → services → data; routes hold no SQL, and the guard does no I/O.
- Bad input gets a clean 4xx. AI calls run in the worker, never in a request.
- Tests use a fake AI client and never spend quota.
- Prefer short, plain code: the owner must be able to explain any 2–3 lines to an evaluator.

## Commands
- Run: `docker compose up --build`
- Load demo data: `docker compose exec api python -m app.seed`
- Measure: `docker compose exec api python -m app.report`
- Test: `pip install -e ".[dev]"` once, `docker compose up -d db`, then `pytest`

## After each piece of work
1. Use the `tester` agent, then the `reviewer` agent.
2. Paste proof for finished requirements into `EVIDENCE.md`.
3. Add measured numbers to `METRICS.md`.
4. Add an honest entry to `BUILDLOG.md`: what AI wrote, what was wrong, what changed.
5. Explain the new code to the owner in plain words.

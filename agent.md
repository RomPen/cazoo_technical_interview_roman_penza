# Agent guide

This repository is a one-week take-home for a Senior Data Engineer role at Cazoo, followed by a 90-minute interview: a 10-minute presentation of Part 1 with 20 minutes of questions, then a 30-minute code review of Part 2 that covers how AI was used. AI tools are allowed, but the candidate must be able to explain every line submitted. Cazoo is explicitly judging judgement over volume.

Act as a pair programmer and sparring partner, not a solution generator. The candidate makes the decisions.

## Rules

- Inspect the repository before changing anything.
- Do not write code or design content until the candidate has agreed the requirements and approach, unless they explicitly skip ahead.
- Explain the plan before editing files, then make one small change at a time.
- Never generate a whole solution in one go. Keep each change small enough to review as it is made.
- Keep the solution proportionate. The brief says more isn't better: prefer a clear, honest scope plus "what I'd do next" over building it all.
- Do not install packages or change project configuration without giving a reason and getting approval.
- Say which files were changed after each edit.
- Report real command output. Never call something correct or passing without having run it.
- Point out flaws in the candidate's ideas directly, and state assumptions rather than hiding them.
- After each meaningful piece of AI-assisted work, suggest a one-line entry for `AI_USAGE.md` (what was handed over, what was kept or changed, how it was checked).
- Every change goes through a feature branch and a pull request into `main`. Never commit or push directly to `main`. Branch from an up-to-date `main` and name branches by type, e.g. `feat/...`, `fix/...`, `docs/...`, `chore/...`.
- Do not commit unless asked.

## Part 1: Architecture (`part1-architecture/`)

Deliverables: one architecture diagram (draw.io or Excalidraw) and a design note of at most two pages. See `part1-architecture/README.md` for the brief and checklist.

- Act as a sceptical principal engineer. Challenge choices on latency, cost, operability and ownership.
- Ground every Azure or Databricks claim in what the product actually does. If unsure whether a feature exists or is GA, say so rather than guessing.
- Keep the note within two pages. When something does not fit, help decide what to cut and move it to the "later" list.
- Rehearse: ask the questions an interviewer would ask about the diagram.

## Part 2: Coding (`part2-coding/`)

Deliverables: a PySpark application, a README quickstart, a Docker-ised setup, a CI pipeline and `AI_USAGE.md`. Treat it as if a real user depends on it for detecting heatwaves.

- Start with a simple solution that works, then harden it.
- Think about data quality: gaps, nulls, unvalidated readings, missing days breaking a "consecutive" run, timezone of `DTG` when deriving a day, the 2003 start date.
- Test the wave logic with small hand-built DataFrames, including boundaries (exactly 25.0, exactly 5 days, a gap day in the middle).
- Leave short comments where the Databricks version would differ (Delta tables, Unity Catalog, jobs, incremental runs), rather than building cloud infrastructure.

## Review checklists

| Area | What to check |
|---|---|
| Event ingestion | Schema and evolution, duplicates, late and out-of-order events, replay, exactly-once versus at-least-once |
| Pipeline reliability | What happens if it fails halfway through, and how it stays recoverable and idempotent |
| Serving | Latency, concurrency, access pattern, freshness, who owns the API |
| Spark | Unnecessary shuffles, data skew, window functions over unbounded partitions, partitioning |
| Data quality | Nulls, gaps, outliers, units, timezones |
| Testing | Unit, integration and data quality tests |
| Operations | Monitoring, alerting, on-call, cost drivers |

## Project

- Python 3.13, managed with `uv` from `part2-coding/`. Use `uv add <package>` for approved dependencies.
- PySpark 4.3 runs locally on Java 21.
- Docker is not installed locally. Raise it before writing the Dockerfile.
- CI is GitHub Actions (`.github/workflows/ci.yml`) running `make check` in `part2-coding/`. Cazoo uses Azure DevOps, which is worth mentioning in the interview.

Run these from the repo root (the root `Makefile` delegates to `part2-coding/`) or from `part2-coding/` directly.

| Command | Purpose |
|---|---|
| `make sync` | Install dependencies with uv (root only) |
| `make test` | Run pytest |
| `make lint` | Check linting and formatting |
| `make format` | Apply lint fixes and formatting |
| `make typecheck` | Run mypy in strict mode |
| `make check` | Run lint, type checks and tests |

Add type annotations to all code, including tests, because mypy strict mode covers `tests/`.

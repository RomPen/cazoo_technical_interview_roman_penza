# Cazoo Senior Data Engineer assessment

Two parts, in two folders:

| Part | Folder | What it is | Interview slot |
|---|---|---|---|
| 1. Architecture | [`part1-architecture/`](part1-architecture/) | Extend the Azure/Databricks platform for real-time events and low-latency serving to the dealer portal. One diagram and a design note of at most two pages. | 10 min presentation + 20 min questions |
| 2. Coding | [`part2-coding/`](part2-coding/) | A PySpark application that detects KNMI heatwaves and coldwaves at De Bilt, built as if a real user depends on it. | 30 min code review |

[`AI_USAGE.md`](AI_USAGE.md) records which AI tools were used, for what, and how the output was checked.

## Quickstart

See [`part2-coding/README.md`](part2-coding/README.md). In short:

```sh
cd part2-coding
uv sync
make check
```

## Submission

Send the diagram, design note and repository link at least a day before the interview.

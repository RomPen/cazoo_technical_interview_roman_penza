# AI usage

Required by the brief: which tools were used, what was handed to them, what was changed or thrown
away, and how the result was checked. Keep it short and honest; the interviewers will ask about it.

## Tools

- Claude Code (Claude Opus 5.5)

## Log

| Date | Part | What I handed to the tool | What I kept, changed or threw away | How I checked it |
|---|---|---|---|---|
| 2026-12-08 | Setup | Scaffold the repo from a personal template, split into Part 1 and Part 2 | | Ran `make check` locally |
| 2026-12-10 | Part 2 | Write the heatwave and coldwave detection and its boundary tests | Kept after review; thresholds and inclusive or exclusive boundaries follow KNMI's definitions | Compared the output with KNMI's published lists for De Bilt: all 13 heatwaves since 2003 and the 2012 coldwave match exactly; `make check` passes |

## How I checked the result overall

<!-- e.g. hand-verified known heatwaves against KNMI's published list, reviewed every line before committing -->

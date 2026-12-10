# AI usage

Required by the brief: which tools were used, what was handed to them, what was changed or thrown
away, and how the result was checked. Keep it short and honest; the interviewers will ask about it.

## Tools

- Claude Code (Claude Opus 5.5)

## Log

| Date | Part | What I handed to the tool | What I kept, changed or threw away | How I checked it |
|---|---|---|---|---|
| 2026-12-08 | Setup | Scaffold the repo from a personal template, split into Part 1 and Part 2 | | Ran `make check` locally |
| 2026-12-08 | Part 1 | Review my proposal (Event Hubs, Structured Streaming, Lakebase) against the brief, acting as a sceptical reviewer | Kept the direction; clarified that Event Hubs does not write Delta itself and set a 5-minute freshness target | Read the brief's checklist against each point |
| 2026-12-08 | Part 1 | Draft the design note and diagram from the agreed solution | Rewrote the architecture myself: raw layer feeding a streaming Lakebase path and a dbt reporting path, plus a versioned data-team API. Removed a nightly reconcile job and an unverified Lakebase cost guess | Product claims checked against Microsoft Learn and Databricks docs (Lakebase GA on Azure, synced table modes, Event Hubs retention); prices from the Azure Retail Prices API; all links checked to load |
| 2026-12-10 | Part 1 | Redraw the diagram as a left-to-right flow and shorten the note to two pages | Kept; removed the "interview focus" label; added a note that table and column names are provisional | Rendered the SVG and checked the layout |
| 2026-12-10 | Part 2 | Profile the KNMI file before designing | Chose the KNMI day convention (timestamps mark the interval end, UTC) and an 80% coverage rule from what it found | Every finding came from PySpark queries on the real file |
| 2026-12-10 | Part 2 | Write the daily aggregation and its tests | Kept after review | Checked against the real file: 37.5 °C on 25 July 2019 matches the De Bilt record |
| 2026-12-10 | Part 2 | Write the heatwave and coldwave detection and its boundary tests | Kept after review; thresholds and inclusive or exclusive boundaries follow KNMI's definitions | Compared the output with KNMI's published lists for De Bilt: all 13 heatwaves since 2003 and the 2012 coldwave match exactly; `make check` passes |
| 2026-12-10 | Part 2 | Write validation, the `heatwaves` command, the Streamlit dashboard, Docker and the README | Chose Streamlit for local review and Colima for Docker. Constrained pandas below 3 after PySpark warned about it, and cut the image from 8 GB to 2 GB by keeping uv's cache out of it | Ran the pipeline locally and in Docker and compared the CSVs (identical); health-checked the dashboard locally and in Docker; `make check` passes |
| 2026-12-10 | Part 2 | Add `make help`, and turn the KNMI comparison into an integration test that downloads KNMI's lists live | I asked for the integration label, the skip-with-warning behaviour and keeping it out of CI. After my own machine failed on HTTPS certificates, I had it verify with `certifi` so others need no setup | Ran it against KNMI's live site with system certificates disabled (passes) and checked plain `urllib` fails in the same setup; parser has offline unit tests |
| 2026-12-10 | Part 1 | Turn the Lakebase cost from "to confirm" into an estimate, and export the note to PDF | Kept as an estimate: compute uses Databricks' published rate of 0.213 DBU per CU-hour; the sync pipeline's DBU usage is not published, so it is a labelled assumption | Rates read from Microsoft's Azure Databricks pricing page and the Azure Retail Prices API; checked each PDF page as an image (diagram page plus two pages of note) |

## How I checked the result overall

- **Against an independent source:** the pipeline's output on the real file matches KNMI's own
  published heatwave and coldwave lists for De Bilt row for row. `test_knmi_reference.py` keeps it
  that way.
- **Boundaries by hand:** tests use small hand-built inputs for each rule (exactly 25.0, exactly
  5 days, a missing day, the midnight reading), so each expected answer can be checked by reading it.
- **Real output only:** results were taken from commands actually run (`make check`, the pipeline
  locally and in Docker), never assumed.
- **Claims about Azure and Databricks** in Part 1 were checked against current documentation.
  Where a figure is not published (the Lakebase sync pipeline's DBU usage, the DBUs per D4ds v5
  VM), the cost table says it is an assumption.
- **Live comparison:** `make integration` reruns the whole pipeline and compares its CSVs with
  KNMI's website as it is today.

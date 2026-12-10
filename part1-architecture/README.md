# Part 1: Architecture

Extend Cazoo's existing data platform for real-time event data and low-latency serving to a
user-facing dealer portal.

## What you need to produce

| # | Deliverable | Where | Limit |
|---|---|---|---|
| 1 | One architecture diagram: events flowing in, data served out, alongside the existing platform | `diagram/` (`.drawio` source plus an exported `.png` or `.svg`) | One diagram |
| 2 | A design note (or a short slide deck covering the same ground) | `design-note.md`, exported to PDF to send | Two pages |
| 3 | A 10-minute presentation of the above, then 20 minutes of questions | You | 10 minutes |

Send the diagram and the design note at least a day before the interview.

## The starting point (given)

| Layer | Today |
|---|---|
| Cloud | Azure |
| Storage | ADLS, Databricks lakehouse, Delta tables in medallion layers, Unity Catalog |
| Ingestion | Azure Data Factory, mostly daily batch: APIs, third-party files, production SQL Server |
| Transformation | dbt on Databricks |
| Consumption | Power BI, analytics teams |
| Engineering | Terraform, Azure DevOps CI/CD |

The shift: the platform serves reports today, and next it must serve **products**.

## The two problems

1. **Event data.** Website and apps publish events (ad views, searches, enquiries). Azure Event
   Grid moves events between systems, Azure Event Hubs receives them into the platform. Land them
   in the lakehouse reliably. The pattern is not settled, so you choose it.
2. **Serving dealers.** Each dealer sees, in their portal, how each of their ads performs: views,
   enquiries, and a comparison with similar cars. As fresh as possible. The portal is built and run
   by a separate feature team and must feel modern and responsive.

## What the note must cover (checklist)

Tick these off as the note covers each one. The interviewers will check against this list.

- [ ] **Options considered and why you rejected them**
- [ ] **How events land:** schema, duplicates, late or out-of-order events, replay
- [ ] **Where the portal reads from**, and why that store and access pattern
- [ ] **Thin slice to production first**, and what comes later
- [ ] **Failure modes:** how it fails, how we'd know, what on-call looks like
- [ ] **Security and access**, and how it fits CI/CD, testing and Terraform
- [ ] **Rough running cost** and what drives it
- [ ] **Working with the feature team:** who owns what, what you agree with them (contracts, SLAs)
- [ ] **Assumptions stated**, and every open point decided with a reason

## Decisions you have to make

These are left open by the brief. Each needs a choice and a one-line reason in the note.

### 1. How events get from Event Hubs into Delta

| Option | Notes to weigh |
|---|---|
| Databricks Structured Streaming reading Event Hubs (Kafka endpoint) into bronze Delta | Stays in the existing platform and Unity Catalog. Checkpoints give replay. Can run continuously or as triggered micro-batches, which is a cost/latency dial. |
| Lakeflow Declarative Pipelines (formerly Delta Live Tables) on the same source | Managed streaming with built-in data quality expectations. Less code, more platform lock-in, a different cost model. |
| Event Hubs Capture to ADLS, then Auto Loader into Delta | Cheap and decoupled, a durable raw archive for free. Adds minutes of latency (capture window). |
| Azure Stream Analytics or Azure Functions | New tool outside Databricks and dbt. Usually a rejected option, but say why. |
| ADF | Batch-oriented. Fine as the baseline to reject. |

Things to pin down whichever you pick: event envelope and schema (who owns it, how it evolves, a
schema registry or contract tests), event ID for deduplication, event time versus ingestion time,
watermarks for late data, Event Hubs retention for replay, partition key.

### 2. Where the dealer portal reads from

| Option | Notes to weigh |
|---|---|
| Databricks SQL warehouse queried directly by the portal | Simplest, no copy. Weigh latency, concurrency, cold starts and cost of an always-on warehouse behind a user-facing app. |
| Lakebase (Databricks-managed Postgres) with tables synced from Delta | Low-latency row lookups, stays inside Databricks and Unity Catalog. Check current feature status before relying on it. |
| Azure-native operational store (Azure SQL, Postgres Flexible Server, Cosmos DB) fed from gold | Familiar to app teams, millisecond reads. You own the sync job and a second copy. |
| Cache layer (Azure Cache for Redis) in front of any of the above | Helps hot reads; adds invalidation complexity. Often a "later". |

Also decide: does the portal call the store directly, or an API you own? What is the access
pattern (dealer ID → their ads, with pre-computed comparison against similar cars)? How "fresh"
is fresh enough: seconds, minutes, hourly? Define "similar cars" (make, model, age, price band,
mileage) and where it is computed (dbt in gold, batch, not in the hot path).

### 3. Ownership boundary with the feature team

Who owns the event schema, the serving store, the API, the SLA, on-call for each part, and how
breaking changes are agreed (data contracts, versioning).

## Suggested thin slice

Pick one event (e.g. ad view), one metric (views per ad per day, near real time), one serving
path, one dealer cohort behind a feature flag. Everything else (enquiries from calls and
WhatsApp, the similar-cars comparison, a cache) goes on the "later" list.

## Preparing for the 10 minutes

- Lead with the diagram. Walk it left to right: producers → Event Grid → Event Hubs → bronze →
  silver → gold → serving store → portal, with the existing batch platform alongside.
- One slide or paragraph per checklist item is too much for 10 minutes. Lead with decisions and
  trade-offs, and keep the detail for questions.
- Expect questions on: duplicate handling end to end, what happens if the stream is down for an
  hour, backfilling a schema change, cost of always-on compute, and who gets paged.

## Layout

- `design-note.md`: the note (two pages max)
- `design-note.pdf`: the version to send: the diagram on a landscape page, then the note on two A4 pages
- `diagram/`: draw.io or Excalidraw source plus an exported image

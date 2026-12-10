# Real-time events and dealer ad performance: design note

![Architecture](diagram/architecture.svg)

## Summary

Events from Event Hubs land once in a raw Delta table, and two paths read from it. The **portal path** is a
Spark Structured Streaming job that aggregates raw events into a Delta table, which Databricks syncs into
Lakebase. A versioned Data API (`/v1/...`) owned by the data team serves the result to the feature team
within 5 minutes. The **reporting path** is the existing dbt batch, which now also models the streamed data.
Everything stays inside the current Databricks, Unity Catalog, Terraform and Azure DevOps platform.

## Assumptions

- **Volume:** 10–50M events a day, peaking at 1–2k a second; a few thousand dealers and a few hundred
  thousand live ads.
- **Freshness:** under 5 minutes p95 from click to portal. Dealers do not act on second-level figures.
- **Events:** [CloudEvents](https://learn.microsoft.com/en-us/azure/event-grid/cloud-event-schema) via Event
  Grid. The payload carries the ad and dealer IDs, so the hot path needs no join to daily-refreshed dimensions.
- **Similar cars:** same make, model, age band and price band; a daily benchmark is enough.
- **Region:** UK South, where Lakebase is
  [generally available](https://learn.microsoft.com/en-us/azure/databricks/release-notes/lakebase/).

> **Note on names:** table and column names in this note (for example `ad_id`, `dealer_id`, `hour_start`,
> `ad_performance_hourly`) are provisional examples. We do not have Cazoo's actual data schema, and real
> names would follow the existing conventions.

## Options considered

| Decision | Chosen | Rejected, and why |
|---|---|---|
| Ingestion | Structured Streaming via the [Event Hubs Kafka endpoint](https://learn.microsoft.com/en-us/azure/event-hubs/azure-event-hubs-apache-kafka-overview) | Event Hubs Capture and Auto Loader: minutes of extra latency. Stream Analytics, Functions, ADF: new tools or batch-only. Lakeflow Declarative Pipelines: a later candidate |
| Serving store | [Lakebase synced tables](https://learn.microsoft.com/en-us/azure/databricks/oltp/projects/sync-tables) | SQL warehouse called directly: concurrency, cold starts, cost. Postgres Flexible Server: the fallback, but we would own the sync |
| Contract | Data API owned by the data team | Feature team reading tables: the schema becomes the contract, so every storage change is a cross-team migration |
| API hosting | [Azure Container Apps](https://learn.microsoft.com/en-us/azure/container-apps/overview) | [Databricks Apps](https://learn.microsoft.com/en-us/azure/databricks/dev-tools/databricks-apps/): an alternative, status to verify |

## How events land

An ingest stream appends every event to a raw Delta table unchanged, with Event Hubs partition, offset and
enqueued time. Raw is the single point of replay and audit.

- **Schema:** a versioned CloudEvents `type` (for example `ad.viewed.v1`). Producers own the payload; changes
  are additive, and breaking changes ship as a new version.
- **Duplicates:** both paths deduplicate on the CloudEvents `id`; the stream uses
  [`dropDuplicatesWithinWatermark`](https://learn.microsoft.com/en-us/azure/databricks/structured-streaming/watermarks).
- **Late events:** the portal aggregation uses a 2-hour watermark. Later events stay in raw and are still
  counted by reporting.
- **Replay:** Event Hubs retention is set to the Standard maximum of
  [7 days](https://learn.microsoft.com/en-us/azure/event-hubs/event-hubs-quotas), up from the 24-hour default.
  Streams restart from checkpoints; beyond 7 days, both paths rebuild from raw.

## Serving the dealer portal

1. **Aggregate stream:** a [stateful aggregation](https://learn.microsoft.com/en-us/azure/databricks/structured-streaming/stateful-streaming)
   of views and enquiries per ad per hour. A MERGE in
   [`foreachBatch`](https://learn.microsoft.com/en-us/azure/databricks/structured-streaming/foreach) sets
   absolute counts, so a replayed batch rewrites the same numbers instead of double counting.
2. **Aggregated table:** Delta in Unity Catalog with a primary key on ad and hour, and
   [Change Data Feed](https://learn.microsoft.com/en-us/azure/databricks/delta/delta-change-data-feed) enabled,
   which continuous sync requires.
3. **Lakebase:** a continuous synced table with seconds of lag; about 2–3 minutes end to end.
4. **Data API:** `GET /v1/dealers/{dealerId}/ads/performance` returns views and enquiries for today, 7 and 30
   days, the segment benchmark, and a `dataAsOf` timestamp. Old versions live 3 months after a new one ships.

Because the paths deduplicate independently, portal figures can differ slightly from Power BI. The portal is
near-real-time; dbt is the source of truth for history. A daily check alerts if they diverge by more than 1%.

## Thin slice, then later

First: `ad.viewed.v1` and views per ad today, end to end through `/v1`, for an internal dealer cohort behind
a feature flag, with monitoring from day one. Then: enquiries, the similar-cars benchmark, calls and
WhatsApp enquiries, a cold archive, and a cache only if latency data shows a need.

## Failure, monitoring and on-call

| Failure | Detected by | Recovery |
|---|---|---|
| Stream job or sync stops | Data older than 15 minutes | Auto-retry from checkpoint; the API serves an older `dataAsOf` meanwhile |
| Bad or unexpected events | Parse-failure rate | Fix the parser or contract, reprocess from raw |
| API slow or failing | p95 over 200 ms, availability under 99.9% | Scale replicas or roll back |
| Portal and reports diverge | Daily divergence check | Investigate deduplication or late data |

The data team is paged for freshness and API SLOs, so its on-call now covers a user-facing service. The
feature team is paged for portal errors.

## Security, CI/CD, testing and IaC

Jobs run as service principals with least-privilege Unity Catalog grants. The feature team's backend calls
the API with a Microsoft Entra ID token; the browser never calls it directly. The API connects to Lakebase
as its own service principal using [hourly OAuth tokens](https://learn.microsoft.com/en-us/azure/databricks/oltp/projects/authentication),
with a read-only Postgres role on the read model. The pool refreshes tokens for new connections, and the
client secret sits in Key Vault, read via the Container App's managed identity. The API filters every query
by the caller's dealer ID. Private endpoints cover Event Hubs, ADLS, Lakebase and the API. [Terraform](https://learn.microsoft.com/en-us/azure/databricks/dev-tools/terraform/)
provisions the infrastructure and [Asset Bundles](https://learn.microsoft.com/en-us/azure/databricks/dev-tools/bundles/)
deploy the jobs, through Azure DevOps with an approval gate. Tests cover the aggregation logic with small
DataFrames, an end-to-end run from a dev Event Hub to the API, and the OpenAPI contract in both teams' pipelines.

## Cost

About £1,600 a month, an estimate from UK South list prices in the
[Azure Retail Prices API](https://learn.microsoft.com/en-us/rest/api/cost-management/retail-prices/azure-retail-prices)
and Databricks' [DBU rates by SKU](https://learn.microsoft.com/en-us/azure/databricks/resources/pricing).

| Component | Monthly |
|---|---|
| Stream cluster for both jobs, 3 × D4ds v5 (assumes 1 DBU/h per VM) | ~£940 |
| Continuous Lakebase sync, a serverless pipeline (assumes ~1 DBU/h at £0.38) | ~£280 |
| Data API on Container Apps, 2 replicas | ~£160 |
| Lakebase compute, 2 CU with one HA secondary: 2,920 CU-h × 0.213 DBU × £0.23 | ~£140 |
| Event Hubs Standard, 2 throughput units | ~£50–100 |
| Lakebase storage, a few GB at 15 DSU per GB-month | < £10 |

Freshness is the cost lever: triggered sync and 15-minute streams would roughly halve compute.

## Working with the feature team

The versioned Data API is the contract. The data team owns everything up to and including it: pipelines,
Lakebase, the OpenAPI spec and its SLOs (freshness under 5 minutes, p95 under 200 ms, 99.9% availability,
3-month deprecation). The feature team owns dealer authentication, its backend and the portal. Product teams
own event schemas. We agree the spec before the thin slice starts and review it after a month in production.

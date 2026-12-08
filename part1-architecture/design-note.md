# Real-time events and dealer ad performance: design note

<!-- Two pages max when exported. Lead with decisions; push detail to the interview. -->

![Architecture](diagram/architecture.png)

## Context and assumptions

<!-- Event volumes, freshness target, number of dealers, what "similar cars" means. Decide and say why. -->

## Options considered

<!-- Ingestion and serving options, and why each rejected one was rejected. -->

## How events land

<!-- Schema and ownership, duplicates, late and out-of-order events, replay. -->

## Serving the dealer portal

<!-- Store, access pattern, freshness, API boundary. -->

## Thin slice first, then later

<!-- What ships first to production, and the ordered "later" list. -->

## Failure, monitoring and on-call

<!-- How it fails, how we'd know, who is paged. -->

## Security, CI/CD, testing and IaC

<!-- Identities, Unity Catalog grants, network, Terraform modules, Azure DevOps pipelines, tests. -->

## Cost

<!-- Rough monthly figure and its drivers. -->

## Working with the feature team

<!-- Who owns what; contracts and SLAs agreed. -->

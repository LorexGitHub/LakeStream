# Keep the declarative pipeline and do not add dbt

Bronze, silver and gold stay in the Databricks declarative pipeline. The first version depends on showing which rows were rejected and why, and dbt-databricks has no released support for row-dropping expectations: its data tests report bad rows but leave them in the table. Showing dbt in the portfolio is not a goal in itself, so it has to earn its place by what it improves here, and today it does not improve enough to justify a second tool.

Decided in [#63](https://github.com/LorexGitHub/StoreAtlas/issues/63), from the research in [dbt-fit.md](https://github.com/LorexGitHub/StoreAtlas/blob/research/dbt-fit/docs/research/dbt-fit.md).

## Considered options

- **dbt for gold only.** Adds SQL unit tests and a docs site, but gold would stop updating in the same pipeline run as silver.
- **dbt for silver and gold.** Would define the rules once, but loses the expectations and the event-log metrics that `gold_pipeline_health` reads. The new sales model rewrites silver and gold anyway, so this would cost less than it does today, and it is still not worth it.

## Consequences

- Business figures are tested by the fixture run in `integration/`, with known input files and assertions on exact values. It needs Databricks and uses some daily quota, so the offline CI gates will not catch a wrong figure.
- Revisit if dbt-databricks releases support for expectations.

# What dbt can do with this pipeline on Databricks Free Edition

Research for [#57](https://github.com/LorexGitHub/StoreAtlas/issues/57), part of the map in [#54](https://github.com/LorexGitHub/StoreAtlas/issues/54). Sources were read on 2026-12-26. Nothing was run against Databricks, so everything here comes from docs, adapter source code and this repo. The last section lists what is still unverified.

## Short answer

- dbt can run here on paper. It needs one serverless or pro SQL warehouse and a job task, and Free Edition has both. No Databricks page read for this note confirms a dbt task on Free Edition by name.
- dbt cannot replace the row-dropping expectations like for like today. The adapter has no released setting for them. dbt data tests report bad rows after a model is built; they do not remove them.
- dbt's strongest addition is unit tests on the transformation SQL. They do not support models materialized as materialized views, so tested models would be tables, views or incremental tables.
- **Leaning, not a decision:** if dbt is wanted, use it for gold only and keep bronze and silver in the declarative pipeline. If dbt has no purpose beyond the tests already in `integration/`, keep the pipeline as it is.

## What the pipeline does today

From `pipelines/`, `databricks.yml` and `integration/` in this repo:

| Layer | Objects | Mechanism |
| --- | --- | --- |
| Bronze | `pulse_transactions_bronze`, `pulse_users_bronze` | streaming tables over Auto Loader (`STREAM read_files`) |
| Dimension | `pulse_dim_stores` | materialized view over a CSV |
| Silver | `pulse_transactions_validated` | streaming table, 5 `DROP ROW` expectations |
| Silver | `pulse_transactions_silver`, `pulse_users_silver` | materialized views with `row_number()` dedup; users has 2 `DROP ROW` and 1 warn-only expectation |
| Gold | `gold_pulse_events`, `gold_pulse_sales_fact`, `gold_pulse_customers`, `gold_pulse_rejects` | materialized views |
| Health | `gold_pipeline_health` | plain view over `event_log()`, created by a job task after the update |

Two details matter for the comparison:

1. `gold_pulse_rejects` repeats the five transaction rules in a `CASE`, because an expectation drops a row without keeping it. The rules exist twice.
2. `integration/run.py` already works like dbt's singular tests: each file returns one row per violation. It needs a deploy and a full refresh first.

## Findings

### Does it run on Free Edition?

- Free Edition is serverless only. It allows one 2X-Small SQL warehouse, 5 concurrent job tasks per account and "one active pipeline per pipeline type". Going over the quota shuts compute down for the rest of the day, in extreme cases the month. ([Free Edition limitations](https://docs.databricks.com/aws/en/getting-started/free-edition-limitations))
- The same page restricts outbound internet access to "a limited set of trusted domains" and does not list dbt among the unsupported features. ([Free Edition limitations](https://docs.databricks.com/aws/en/getting-started/free-edition-limitations))
- A dbt task needs `CAN USE` on a serverless or pro SQL warehouse. The dbt process itself can run on serverless job compute. ([dbt task for jobs](https://docs.databricks.com/aws/en/jobs/tasks/dbt))
- Databricks injects `DBT_ACCESS_TOKEN` for the run-as principal, so no token has to be stored for the job. ([dbt task for jobs](https://docs.databricks.com/aws/en/jobs/tasks/dbt))
- Inference: a dbt task fits these limits. The repo's `daily_ingest` job already declares serverless Python tasks that install `boto3`, the same way a dbt task would install `dbt-databricks`. This has not been run.

### dbt tasks in bundles

- Bundles support `dbt_task` with `commands` (at most 10), `project_directory`, `warehouse_id`, `catalog` and `schema`; the source can be the workspace or Git. ([Bundle job task types](https://docs.databricks.com/aws/en/dev-tools/bundles/job-task-types#dbt-task))
- On serverless compute a dbt task needs an `environment_key`. ([Bundle job task types](https://docs.databricks.com/aws/en/dev-tools/bundles/job-task-types))
- Databricks' own `dbt-sql` bundle template has a serverless variant that lists `dbt-databricks>=1.8.0,<2.0.0` as an environment dependency. ([template source](https://github.com/databricks/cli/blob/main/libs/template/templates/dbt-sql/template/%7B%7B.project_name%7D%7D/resources/%7B%7B.project_name%7D%7D.job.yml.tmpl))
- A pipeline task and a dbt task can sit in one job. Databricks gives ingesting with Auto Loader, then transforming with dbt, as an example. ([Use dbt in Lakeflow Jobs](https://docs.databricks.com/aws/en/jobs/how-to/use-dbt-in-workflows))

### Versions

- `dbt-databricks` 1.13.2 was released on 2026-12-18. ([releases](https://github.com/databricks/dbt-databricks/releases)) It requires `dbt-core>=1.11.2,<1.12.9`. ([pyproject.toml](https://github.com/databricks/dbt-databricks/blob/1b74fc2e1120a35d24530b01e3574d4f351a7be4/pyproject.toml))
- dbt v2 lists Databricks as generally available. ([supported data platforms](https://docs.getdbt.com/docs/supported-data-platforms)) The Databricks job task documents only the 1.x adapter package, with a default of `dbt-databricks>=1.0.0,<2.0.0`. ([dbt task for jobs](https://docs.databricks.com/aws/en/jobs/tasks/dbt)) Whether the task can run dbt v2 is unverified.
- Databricks recommends pinning the adapter version. ([dbt task for jobs](https://docs.databricks.com/aws/en/jobs/tasks/dbt))

### Streaming tables and materialized views in dbt

- `dbt-databricks` has `streaming_table` and `materialized_view` materializations. They need Unity Catalog and serverless SQL warehouses. ([dbt: materialized views and streaming tables](https://docs.getdbt.com/reference/resource-configs/databricks-materialized-views))
- Databricks creates one serverless pipeline per standalone streaming table or materialized view. The refresh does not run on the warehouse. ([streaming tables](https://docs.databricks.com/aws/en/sql/mv-st/streaming), [materialized views](https://docs.databricks.com/aws/en/sql/mv-st/materialized))
- That may collide with the limit of one active pipeline per type on Free Edition. The docs do not say how standalone pipelines count, so this is unverified. dbt `table`, `view` and `incremental` models run as ordinary SQL on the warehouse and avoid the question.
- dbt cannot detect that a streaming table's query changed. New SQL applies to future rows only; `--full-refresh` reprocesses what is still in the source. ([dbt: on_configuration_change](https://docs.getdbt.com/reference/resource-configs/databricks-materialized-views#on_configuration_change))
- The adapter code goes further than that page. When no other setting changed, it only issues `refresh streaming table`, without the new SQL. ([streaming_table.sql](https://github.com/databricks/dbt-databricks/blob/1b74fc2e1120a35d24530b01e3574d4f351a7be4/dbt/include/databricks/macros/materializations/streaming_table.sql), [refresh.sql](https://github.com/databricks/dbt-databricks/blob/1b74fc2e1120a35d24530b01e3574d4f351a7be4/dbt/include/databricks/macros/relations/streaming_table/refresh.sql)) A changed streaming query could therefore be ignored until a full refresh. This is a reading of the code and was not tested.

### Reading and taking over pipeline-owned tables

- Tables published by a Unity Catalog pipeline can be queried from other compute, including SQL warehouses, by anyone granted access. By default only the pipeline's run-as identity has it. ([Unity Catalog with pipelines](https://docs.databricks.com/aws/en/ldp/unity-catalog)) In dbt they are declared as [sources](https://docs.getdbt.com/docs/build/sources).
- A pipeline's materialized view cannot be a streaming source outside that pipeline. ([Unity Catalog with pipelines](https://docs.databricks.com/aws/en/ldp/unity-catalog)) A dbt streaming table could read `pulse_transactions_validated` but not `pulse_transactions_silver`. Ordinary batch reads are not restricted.
- A pipeline dataset can be the target of only one operation across all pipelines. ([pipeline limitations](https://docs.databricks.com/aws/en/ldp/limitations)) dbt and the pipeline cannot both own `gold_pulse_events`.
- When a table's definition leaves the pipeline, the old table stays as an inactive object that can still be queried until someone drops it. ([inactive tables](https://docs.databricks.com/aws/en/ldp/unity-catalog#inactive-tables)) Moving gold to dbt under the same names means dropping the old objects. `CLAUDE.md` requires confirmation for a `DROP`. Building under new names or in a new schema first avoids a gap.

### Expectations compared with dbt data tests

| | Pipeline expectation | dbt data test |
| --- | --- | --- |
| When it runs | on each record, as the query writes it ([docs](https://docs.databricks.com/aws/en/ldp/expectations)) | on the built model, as a query that returns failing rows ([docs](https://docs.getdbt.com/docs/build/data-tests)) |
| Effect on a bad row | warn, drop the row, or fail the update ([docs](https://docs.databricks.com/aws/en/ldp/expectations#action-on-invalid-record)) | none; the row stays in the table |
| Effect on the run | only `FAIL UPDATE` stops it | under `dbt build`, a failing test skips downstream models; `severity: warn` does not ([build](https://docs.getdbt.com/reference/commands/build), [severity](https://docs.getdbt.com/reference/resource-configs/severity)) |
| Where the count goes | event log, per rule and per update ([docs](https://docs.databricks.com/aws/en/sql/language-manual/functions/event_log)) | `failures` in `run_results.json` ([docs](https://docs.getdbt.com/reference/artifacts/run-results-json)) |
| Keeps the bad rows | no; needs a [quarantine pattern](https://docs.databricks.com/aws/en/ldp/expectation-patterns#quarantine-invalid-data) | yes with [`store_failures`](https://docs.getdbt.com/reference/resource-configs/store_failures), but each run [replaces](https://docs.getdbt.com/docs/build/data-tests#storing-data-test-failures) the previous failures |
| Can look at other tables | no subqueries on other tables ([docs](https://docs.databricks.com/aws/en/ldp/expectations)) | yes, any `select` |

They do different jobs. An expectation cleans rows; a data test checks a finished table. In dbt, dropping a row means writing the rule in the model's SQL.

- **Stored failures.** They go to a separate `dbt_test__audit` schema by default. ([store_failures](https://docs.getdbt.com/reference/resource-configs/store_failures)) `CLAUDE.md` allows writes only in `workspace.default` without confirmation, so this setting would need a decision.
- **Expectations through dbt.** Databricks SQL accepts `CONSTRAINT ... EXPECT` on standalone [streaming tables](https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-ddl-create-streaming-table) and [materialized views](https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-ddl-create-materialized-view). The adapter does not expose it: the request is open as [issue #634](https://github.com/databricks/dbt-databricks/issues/634), and [PR #1775](https://github.com/databricks/dbt-databricks/pull/1775) proposes an `expectations` setting. The PR was open and unmerged on the day of reading. The current streaming-table macro also ignores model-level constraints. ([create.sql](https://github.com/databricks/dbt-databricks/blob/1b74fc2e1120a35d24530b01e3574d4f351a7be4/dbt/include/databricks/macros/relations/streaming_table/create.sql))
- **Event log.** `event_log()` covers materialized views, streaming tables and pipelines. Only the owner can call it, or query a view built on it. ([event_log](https://docs.databricks.com/aws/en/sql/language-manual/functions/event_log)) A dbt `table` model has no such log. `gold_pipeline_health` depends on it for `dropped_rows.*`, `warned_rows.*` and `last_run_status`.
- **Constraints are not a substitute.** On Databricks, dbt applies `not null` and `check` after the table is created, so a table with the failing data can remain in place. ([dbt constraints](https://docs.getdbt.com/reference/resource-properties/constraints))

### Unit tests

- dbt unit tests run a SQL model against small fixed inputs before it is built. ([dbt unit tests](https://docs.getdbt.com/docs/build/unit-tests))
- They do not support the `materialized view` materialization. They cover SQL models in the current project only. ([same page](https://docs.getdbt.com/docs/build/unit-tests#prerequisites)) The SQL in the declarative pipeline therefore cannot be tested by dbt unless it becomes a dbt model.
- Streaming tables are not on the unsupported list. Whether a model with `STREAM` accepts fixture input is unverified.
- By default each test runs as a query on the warehouse, and the model's direct parents must already exist there; `--empty` builds cheap empty ones. ([same page](https://docs.getdbt.com/docs/build/unit-tests)) They would use the Free Edition quota and need credentials in CI, where every current gate is offline.
- dbt v2 has an opt-in local mode on DuckDB, marked experimental. It still needs the parents to exist in the platform, and some platform functions do not translate. ([same page](https://docs.getdbt.com/docs/build/unit-tests))
- `dbt parse` checks the project without connecting to the warehouse, so it fits the offline gates. ([dbt parse](https://docs.getdbt.com/reference/commands/parse)) `dbt compile` needs a connection. ([dbt compile](https://docs.getdbt.com/reference/commands/compile))

### Docs and lineage

- Unity Catalog records lineage down to column level for queries run on Databricks, and covers pipelines in most cases. ([Unity Catalog lineage](https://docs.databricks.com/aws/en/data-governance/unity-catalog/data-lineage)) It works without dbt and should also cover dbt's queries, since those run on the warehouse (inference).
- dbt adds a static docs site with model lineage, descriptions and metadata that any file host can serve. ([dbt: view documentation](https://docs.getdbt.com/docs/build/view-documentation)) Tables built outside dbt appear as sources, so with dbt for gold only its graph would start at silver.
- For the "lineage shown to an administrator" item in #54, Unity Catalog covers the whole path in all three shapes. dbt docs would add a page that can be hosted outside Databricks.

### Incremental work

- Serverless pipelines try to refresh materialized views incrementally and fall back to a full recompute. `GROUP BY`, inner and left joins, `UNION ALL` and `QUALIFY` with `PARTITION BY` are supported. ([incremental refresh](https://docs.databricks.com/aws/en/ldp/incremental-refresh)) Whether this repo's views really refresh incrementally was not checked.
- A dbt `table` model is rebuilt on every run; an `incremental` model needs its own filter and merge key. ([dbt materializations](https://docs.getdbt.com/docs/build/materializations), [incremental on Databricks](https://docs.getdbt.com/reference/resource-configs/databricks-incremental-models)) At this repo's data size a rebuild is probably cheap, but it was not measured.

## The three shapes

### A. Keep the declarative pipeline

- **Gained:** nothing new to install or learn. Auto Loader, expectations, event-log counts and incremental refresh keep working. One pipeline update fits the Free Edition pipeline limit.
- **Lost:** no tests of the SQL on small inputs without a deploy; no dbt docs site; no dbt in the portfolio.
- **Must be rewritten:** nothing. The duplicate rules in `gold_pulse_rejects` can be fixed inside the pipeline with a quarantine column.

### B. dbt for gold only

- **Gained:** unit tests for the gold logic (sales fact, customers, rejects) if the models are `table` or `view`; data tests in place of some `integration/assertions/`; a docs site for the tables people use; plain tables that need no extra pipelines. Bronze and silver keep their expectations and event-log counts.
- **Lost:** gold no longer updates in the same run graph as silver, so a failed dbt task leaves old gold beside new silver. Automatic incremental refresh of gold goes. Two tools have to be explained and kept up to date. The most error-prone SQL (typing, the rules, dedup) stays outside dbt unit tests.
- **Must be rewritten:**
  - The four gold datasets become dbt models, with silver, bronze and `pulse_dim_stores` as sources.
  - `databricks.yml` gets a dbt task between `run_pipeline` and `health_view`, and a pinned adapter.
  - `integration/run.py` has to run dbt after the pipeline, against `lakestream_test`.
  - CI needs a `dbt parse` step, and `sqlfluff` needs to handle Jinja.
  - The old gold materialized views have to be dropped or left behind under other names.
  - `gold_pipeline_health` keeps working if the table names stay, because its event-log query targets silver. `last_run_status` would not cover the dbt step.
  - `showcase/export.py` and the dashboard are unchanged if the names stay.

### C. dbt for silver and gold

Bronze stays in the pipeline. dbt could also run Auto Loader through a `streaming_table` model, but the ticket's shapes do not need that.

- **Gained:** unit tests reach the logic that needs them most: parsing, the five rules, latest-file-wins dedup. One model can tag each row with its reject reason, and silver and rejects both read from it, so the rules exist once. Lineage from bronze to gold is in one dbt graph.
- **Lost:** expectations, and with them per-rule counts in the event log and the pipeline UI. Incremental streaming in silver has to be rebuilt as an `incremental` model or accepted as a full rebuild. The pipeline is left with bronze only (and possibly the store dimension), which weakens the Databricks-native part of the project.
- **Must be rewritten:** everything in B, plus:
  - `pulse_transactions_validated`, `pulse_transactions_silver` and `pulse_users_silver` as dbt models.
  - The seven dropping expectations as SQL, and the warn-only `known_country` as a data test with `severity: warn`. A dropping rule that evaluates to `NULL` must still reject the row, which is why `gold_pulse_rejects` uses `coalesce(..., false)`.
  - `gold_pipeline_health`: the dropped, warned and last-run metrics need a new source, such as counts from the rejects model and stored dbt run results.
  - The pipeline-based parts of the integration run.

Keeping expectations in C means either waiting for PR #1775 or maintaining a custom macro. Both also bring back the per-table pipelines and their open Free Edition question.

### Side by side

| | A. Pipeline | B. dbt gold | C. dbt silver and gold |
| --- | --- | --- | --- |
| Drops bad rows | expectations | expectations | SQL in the models |
| Per-rule counts | event log | event log | rebuilt from rejects |
| Unit tests | none | gold only | silver and gold |
| Rules defined | twice today; fixable | twice today; fixable | once |
| Main compute | one pipeline | pipeline and warehouse | small pipeline and warehouse |
| Datasets to rewrite | 0 | 4 | 7, plus the health view |

## Leaning

The final choice belongs to a later ticket. The map says that replacing something that works needs a stated reason.

- **C has the weakest case today.** It gives up a working feature (dropping and counting rows) that the adapter cannot yet reproduce, and the first version depends on showing what was rejected and why.
- **B is the better dbt shape** if dbt itself, unit-tested business metrics or a public docs page is a goal. Use `table` or `view` models, not materialized views, so unit tests work and no extra pipelines appear.
- **A is enough** if none of those is a goal.

Two things would change this. One is the new data model: if silver has to be rewritten anyway for POS mapping and organizations, the rewrite cost of C falls. The other is a merged PR #1775.

## Unverified

A small test on the workspace would settle the first three.

1. That a dbt task runs on Free Edition, including installing `dbt-databricks` in its serverless environment.
2. How "one active pipeline per pipeline type" applies to standalone streaming tables and materialized views that dbt creates, above all with several dbt threads.
3. How much of the daily quota a `dbt build` uses. Databricks publishes no figure on the limitations page.
4. That a changed streaming-table query is ignored on a plain `dbt run`; this comes from reading the adapter code.
5. Whether dbt unit tests work on a model that uses `STREAM`.
6. Whether the Databricks dbt task supports dbt v2.

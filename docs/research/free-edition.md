# What Databricks Free Edition can do for LakeStream

Researched 2026-12-19 for issue #3. Status legend: **Yes** = stated in Databricks docs; **Yes (inferred)** = general docs apply and Free Edition docs list no restriction; **No** = documented limitation or confirmed by us; **Unverified** = no primary source found, test it in the workspace.

## Sources

- [L] Free Edition limitations: https://docs.databricks.com/aws/en/getting-started/free-edition-limitations
- [F] Free Edition overview: https://docs.databricks.com/aws/en/getting-started/free-edition
- [S] Serverless compute limitations: https://docs.databricks.com/aws/en/compute/serverless/limitations
- [N] Product name changes: https://docs.databricks.com/aws/en/resources/product-name-changes
- [T] Lineage system tables: https://docs.databricks.com/gcp/en/admin/system-tables/lineage

## Summary

| Capability | Status | Limits / notes |
|---|---|---|
| Auto Loader from UC volumes | Yes (inferred) | Serverless only: use `Trigger.AvailableNow()` (`ProcessingTime`/`Continuous` are unsupported) [S]. You must use UC volumes, not DBFS [S]. External cloud paths need external locations, which we confirmed do not work. Copy S3 data into a managed volume first (boto3 works). |
| Lakeflow Declarative Pipelines + expectations | Yes | **One active pipeline per pipeline type** [L]. CDC database connectors are unsupported [L]. Lakeflow pipelines are a listed feature [F]. Expectations are core pipeline SQL/Python, with no restriction documented. |
| Jobs / Workflows / schedules | Yes, capped | **Max 5 concurrent job tasks per account** [L]. Max run length is 7 days [S]. Scheduling has no documented restriction. Notebook tasks can't use task libraries, so use `%pip` [S]. |
| AI/BI dashboards + Genie | Yes | Listed feature [F]. Runs on the single **2X-Small SQL warehouse** [L]. |
| Git folders (Repos) | Yes (inferred) | No restriction documented. Supports files, notebooks and folders. Dashboard drafts are in preview. |
| Asset Bundles (now "Declarative Automation Bundles") via CLI | Unverified (likely) | Renamed per [N]. The workspace-level REST APIs that the CLI uses are not listed as blocked; only account-level APIs/console are [L]. Test with `databricks bundle deploy` using a PAT. |
| Serverless quotas | Limited | Serverless only, fair-use daily quota. Going over it **shuts compute off for the rest of the day** (in extreme cases, the month) [L]. Notebook compute size is limited. 1 SQL warehouse at 2X-Small. Python/SQL only (no R, no Scala in notebooks) [L][S]. `CACHE TABLE`/`checkpoint()` are unsupported, and most Spark confs are unsupported [S]. |
| Outbound internet from notebooks | Partial | Docs: "limited to a small set of trusted domains" [L]. We confirmed boto3 to S3 works. |
| Storage credentials / external locations | No | Confirmed by us. Custom workspace storage locations are unsupported [L]. |
| System tables | Unverified | Not mentioned in [L]/[F]. Check `SHOW SCHEMAS IN system`. |
| Lineage (UC) | Unverified (likely) | Not in [L]. `system.access.table_lineage` would record NOTEBOOK/JOB/PIPELINE/DASHBOARD_V3 entities [T]. Catalog Explorer's lineage tab is the easy demo. |

## Other relevant limits [L]

- One workspace and one metastore. No account console or account-level APIs.
- No SSO/SCIM. Online tables, clean rooms and legacy features are unsupported.
- Up to 3 Databricks Apps, each auto-stopping after 24 h. One Lakebase project.
- Non-commercial use only, no SLA, and inactive accounts may be deleted.
- LinkedIn verification raises some usage limits.

## Implications for the pipeline

1. Ingest: a boto3 notebook task copies S3 into a managed UC volume. Auto Loader (`cloudFiles`, `availableNow`) or a pipeline reads from the volume.
2. Use one Lakeflow pipeline (bronze/silver/gold with expectations) and stay within one active pipeline.
3. A job orchestrates ingest and then the pipeline refresh on a daily schedule. Keep it to 5 or fewer concurrent tasks.
4. Serve with an AI/BI dashboard and a Genie space on the 2X-Small warehouse.
5. Code lives in a Git folder, deployed with bundles if the CLI test passes.
6. Verify the unverified rows in the workspace and update this file.

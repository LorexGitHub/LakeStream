# The app reads a local copy of gold

The app answers from its own Postgres copy of gold and never queries the Databricks warehouse to serve a request. Free Edition can shut off compute for the day and the warehouse starts cold, so dashboards querying it live would go blank. The dashboard, the assistant and MCP share one query layer in the backend with a fixed set of named questions, which requires the organization and the allowed stores. None of them can send free SQL, so the same question gives the same figure everywhere.

Decided in [#65](https://github.com/LorexGitHub/StoreAtlas/issues/65).

## Considered options

- **Query the warehouse live.** No copy to keep correct, but the app stops working when the quota is used up.
- **Read files exported from gold.** Postgres is already there for logins and row-level security, which files would not get.
- **Copy only changed rows.** Shorter refreshes, but corrected files and new category assignments would need their own handling.
- **Work out alerts on Databricks.** A new closure or opening day would only take effect after a pipeline run.

## Consequences

- Each refresh replaces every copied table in one transaction, so refresh time grows with history.
- The usual week, alerts and data gaps are computed in the backend, so the `integration/` fixture run does not cover them.
- Figures can be out of date. Every screen shows the time of the pipeline run they come from.

# Store Atlas

Databricks data engineering project: S3 sample data, a bronze/silver/gold SQL pipeline, and the Store Atlas showcase globe. Tracker: GitHub issues on `LorexGitHub/StoreAtlas`.

## Project map

- `pipelines/lakestream_pulse.sql`: Auto Loader bronze, silver with data quality expectations, `gold_pulse_events` globe feed, `gold_pulse_rejects` (rows silver left out, with the reason).
- `synthetic/`: seeded synthetic data (`generate.py`, `stores.csv`, weekly CSVs, and a `_dirty.csv` per week with rows for silver to reject). Kept apart from the original video datasets in `transactions/` and `users_dirty.csv`.
- `pulse/`: `warehouse.py` (Databricks CLI and SQL helpers shared by the scripts); `load_next_week.py`.
- `showcase/`: `export.py` reads the tables and writes `site/data/*.json`; `site/` is the public globe page, deployed to GitHub Pages by `pages.yml`. The page computes no totals.
- `assets/`: brand files (`build_brand.py` regenerates them).

Commands:

1. `python synthetic/generate.py`: writes weekly CSVs and `stores.csv` to `synthetic/`.
2. Upload to `/Volumes/workspace/default/lakestream/pulse/`, then `databricks bundle deploy -t dev` and `databricks bundle run lakestream_pulse -t dev`.
3. `python showcase/export.py`: needs the Databricks CLI login; then `python -m http.server -d showcase/site` and open `http://localhost:8000`. Commit the JSON.
4. `pip install --group dev`, then the offline CI gates: `ruff check .`, `ruff format --check .`, `python ci/strict.py`, `coverage run -m pytest`, `node --test tests/showcase.test.mjs`. After fixing strict violations, `python ci/strict.py --update` lowers the baseline; it may never grow.

The project was once called LakeStream. The S3 bucket, the volume path and some file names keep that name; don't rename them.

## Workflow

- A new session starts with a ticket link, pasted on its own or with a short note. Call the `wayfinder-ticket` skill on it without asking; it loads `/mattpocock-skills:wayfinder`: load the map or ticket, claim it, resolve one decision per session. A ticket that is one obvious change skips charting and goes straight to the worktree and PR steps below. If no tracker config exists, run `/setup-matt-pocock-skills`.
- Before changing any file, run `git fetch origin` and create a git worktree on a new branch from `origin/main`. Work only in that worktree, never in the main checkout.
- If a ticket is ambiguous in a way that changes the design, ask before building. If the ambiguity is minor, take the simplest reading, state the assumption in the PR, and continue.

## Branches, commits, PRs

- Branches: `feat/<ticket-id>-slug` or `fix/<ticket-id>-slug`. `prototype/` and `research/` stay for wayfinder tickets.
- Commits: imperative sentence-case subject, no prefix, small commits.
- Open the PR yourself after pushing. The body has the ticket link (`Closes #N`), what changed, and how it was verified. PRs merge with merge commits.
- Every ready PR auto-merges once CI is green (`automerge.yml` plus the "main requires green CI" ruleset). `Closes #N` then closes the ticket. Open a draft PR to hold a change back.
- Comment on the ticket with the PR link and the verification result. Never close a ticket by hand; the merge closes it.
- After a merge, remove the worktree and delete the local branch. GitHub deletes the remote branch.

## Definition of done

The change ran against real Databricks data or a real build: run the SQL pipeline, or run `python showcase/export.py` and open the showcase page. Confirm row counts or the rendered output. If it can't be run, say so in the PR.

## Data conventions

- Medallion tables are named `bronze_*`, `silver_*`, `gold_*`.
- Silver dedups and enforces data quality expectations. Bronze keeps lineage columns.

## Databricks safety

- Use read-only SQL by default.
- Write only in `workspace.default`. Anything outside it needs confirmation.
- `DROP`, `TRUNCATE`, `DELETE` and `OVERWRITE` always need confirmation.

## Autonomy

- Without asking: edit files, run read-only SQL and scripts, commit, push the feature branch, open the PR.
- Ask first: merging by hand while CI is red, deleting anything, force-pushing, writes outside `workspace.default`.

## Hygiene

- Never commit credentials or Databricks tokens.
- Don't commit `__pycache__`.
- Keep `graphify-out/` churn out of ticket PRs.

## Changing this file

Changes to CLAUDE.md go through a PR like any other ticket work. The first version was pushed straight to `main` as a one-time exception.

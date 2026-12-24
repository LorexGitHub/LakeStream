import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
DASHBOARD = json.loads((ROOT / "dashboards" / "store_atlas.lvdash.json").read_text())
FACT_SQL = (ROOT / "pipelines" / "lakestream_pulse.sql").read_text()
HEALTH_SQL = (ROOT / "pipelines" / "gold_pipeline_health.sql").read_text()


def widgets():
    return [item["widget"] for page in DASHBOARD["pages"] for item in page["layout"]]


def kind(widget):
    return widget.get("spec", {}).get("widgetType", "text")


def queries(widget):
    return widget.get("queries", [])


def fact_columns():
    body = FACT_SQL.split("CREATE OR REFRESH MATERIALIZED VIEW gold_pulse_sales_fact")[1].split("FROM pulse_")[0]
    return set(re.findall(r"(?:AS\s+|\bt\.)(\w+)\s*(?:,|$)", body, re.M))


def test_every_widget_reads_a_defined_dataset():
    datasets = {d["name"] for d in DASHBOARD["datasets"]}
    used = {q["query"]["datasetName"] for w in widgets() for q in queries(w)}
    assert used <= datasets


def test_sales_dataset_reads_the_fact_table_with_columns_it_has():
    sales = next(d for d in DASHBOARD["datasets"] if d["name"] == "sales")
    sql = "".join(sales["queryLines"])
    assert "FROM gold_pulse_sales_fact" in sql
    selected = set(re.findall(r"\w+", sql.split("SELECT")[1].split("FROM")[0]))
    assert selected <= fact_columns()


def test_every_sales_chart_reads_the_fact_so_filters_reach_it():
    charts = [w for w in widgets() if kind(w) in ("line", "bar", "pie")]
    assert charts
    assert {q["query"]["datasetName"] for w in charts for q in queries(w)} == {"sales"}


def test_filters_cover_date_store_and_category_on_the_fact():
    filters = [w for w in widgets() if kind(w).startswith("filter-")]
    fields = {f["fieldName"] for w in filters for f in w["spec"]["encodings"]["fields"]}
    assert fields == {"sale_date", "store_location", "category"}
    assert {q["query"]["datasetName"] for w in filters for q in queries(w)} == {"sales"}


def test_health_datasets_use_metrics_the_view_produces():
    health = "".join(next(d for d in DASHBOARD["datasets"] if d["name"] == "health")["queryLines"])
    for metric in re.findall(r"metric = '(\w+)'", health):
        assert f"'{metric}' AS metric" in HEALTH_SQL


def test_health_tiles_do_not_use_two_argument_if():
    # Databricks requires if(cond, a, b); the two-argument form fails when the dataset loads.
    health = "".join(next(d for d in DASHBOARD["datasets"] if d["name"] == "health")["queryLines"])
    assert not re.search(r"\bif\([^,()]*,[^,()]*\)", health)


def test_bundle_deploys_the_dashboard_on_the_warehouse_variable():
    bundle = (ROOT / "databricks.yml").read_text()
    assert "file_path: dashboards/store_atlas.lvdash.json" in bundle
    assert "warehouse_id: ${var.warehouse_id}" in bundle
    assert "embed_credentials: true" in bundle


def test_widgets_do_not_overlap():
    for page in DASHBOARD["pages"]:
        taken = {}
        for item in page["layout"]:
            p, name = item["position"], item["widget"]["name"]
            for x in range(p["x"], p["x"] + p["width"]):
                for y in range(p["y"], p["y"] + p["height"]):
                    assert (x, y) not in taken, f"{name} overlaps {taken[x, y]}"
                    taken[x, y] = name

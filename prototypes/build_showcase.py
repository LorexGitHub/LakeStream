# PROTOTYPE: renders synthetic worldwide transactions into showcase.template.html -> showcase.html
import csv, glob, json, pathlib, sys, urllib.request
here = pathlib.Path(__file__).parent
root = here.parent
sys.path.insert(0, str(root / "synthetic"))
from generate import CITIES

# synthetic stores only: the video data has no store coordinates
files = glob.glob(str(root / "synthetic" / "transactions" / "*.csv"))
rows = [x for f in files for x in csv.DictReader(open(f))]
rows.sort(key=lambda x: x["transaction_date"])
cities = {c: v[:2] for c, v in CITIES.items()}
cats = sorted({x["category"] for x in rows})
names = list(cities)
tx = [[x["transaction_date"], names.index(x["store_location"]), cats.index(x["category"]), float(x["total_amount"]),
       " ".join(x["product_name"].split()).title()] for x in rows]
data = json.dumps({"cities": cities, "cats": cats, "tx": tx}, separators=(",", ":"))
cache = here / ".world-atlas-countries-50m.json"
if not cache.exists():
    cache.write_bytes(urllib.request.urlopen("https://cdn.jsdelivr.net/npm/world-atlas@2.0.2/countries-50m.json").read())
html = (here / "showcase.template.html").read_text(encoding="utf-8").replace("__WORLD__", cache.read_text(encoding="utf-8"))
(here / "showcase.html").write_text(html.replace("__DATA__", data), encoding="utf-8")
print(f"{len(tx)} transactions, {len(cities)} stores")

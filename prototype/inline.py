"""PROTOTYPE: inline libs, land data and stores into one double-clickable showcase.html."""

import csv
import json
import pathlib

here = pathlib.Path(__file__).parent
html = (here / "showcase.src.html").read_text()
stores = [
    {"name": r["store_location"], "lon": float(r["longitude"]), "lat": float(r["latitude"]), "region": r["region"]}
    for r in csv.DictReader((here.parent / "synthetic" / "stores.csv").open())
]
for marker, text in {
    "/*D3ARRAY*/": (here / "d3array.js").read_text(),
    "/*D3GEO*/": (here / "d3geo.js").read_text(),
    "/*TOPO*/": (here / "topo.js").read_text(),
    "/*LAND*/": (here / "land.json").read_text(),
    "/*STORES*/": json.dumps(stores),
}.items():
    html = html.replace(marker, text)
(here / "showcase.html").write_text(html)
print("wrote", here / "showcase.html", len(html) // 1024, "KB")

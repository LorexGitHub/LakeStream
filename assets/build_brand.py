"""Build the Store Atlas brand assets (SVG + PNG + ICO) into assets/.

Run: python assets/build_brand.py   (PNG export needs Microsoft Edge installed)
"""

import itertools
import json
import math
import pathlib
import subprocess
import tempfile
from typing import NamedTuple

from PIL import Image

OUT = pathlib.Path(__file__).parent
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
LAND = OUT.parent / "showcase/site/land.json"  # the globe page draws its land from the same file
TILE, EDGE_LINE, WHITE, DIM = "#0a0a0a", "#333333", "#f2f2f2", "#4a4a4a"  # the globe page's own colours
FG_LIGHT, FG_DARK = "#16181d", WHITE


class Globe(NamedTuple):
    x: float  # centre and radius on a 100 x 100 tile
    y: float
    r: float
    lon: float  # the point of the Earth that faces the viewer
    lat: float
    cells: int  # dots across the globe
    land: float  # dot radius, as a share of a cell
    sea: float
    disc: str  # fill behind the dots
    spikes: tuple  # (angle in degrees, height) of each store spike
    spike_width: float


LOGO = Globe(47, 55, 34, 12, 18, 17, 0.4, 0.15, "none", ((68, 15), (43, 21), (16, 10)), 2.8)
# fewer and larger parts, so a 16 px tab icon stays readable
ICON = Globe(44, 57, 37, 16, 10, 8, 0.55, 0, "#444444", ((68, 14), (40, 21)), 6)


def land_rings():
    """The coastlines in land.json (TopoJSON) as rings of (longitude, latitude)."""
    topo = json.loads(LAND.read_text(encoding="utf-8"))
    (sx, sy), (tx, ty) = topo["transform"]["scale"], topo["transform"]["translate"]
    arcs = []
    for deltas in topo["arcs"]:
        x = y = 0
        arc = []
        for dx, dy in deltas:
            x, y = x + dx, y + dy
            arc.append((x * sx + tx, y * sy + ty))
        arcs.append(arc)
    polygons = [p for shape in topo["objects"]["land"]["geometries"] for p in shape["arcs"]]
    # a negative index ~i is arc i, reversed
    return [[pt for i in ring for pt in (arcs[i] if i >= 0 else arcs[~i][::-1])] for p in polygons for ring in p]


RINGS = land_rings()


def is_land(lon, lat):
    inside = False
    for ring in RINGS:
        for (x1, y1), (x2, y2) in itertools.pairwise(ring):
            if (y1 > lat) != (y2 > lat) and lon < (x2 - x1) * (lat - y1) / (y2 - y1) + x1:
                inside = not inside
    return inside


def lonlat(x, y, g):
    """The place on Earth seen at (x, y) on a unit disc, y up (inverse orthographic projection)."""
    z, tilt = math.sqrt(1 - x * x - y * y), math.radians(g.lat)
    lat = math.asin(z * math.sin(tilt) + y * math.cos(tilt))
    lon = math.radians(g.lon) + math.atan2(x, z * math.cos(tilt) - y * math.sin(tilt))
    return (math.degrees(lon) + 180) % 360 - 180, math.degrees(lat)


def dot(x, y, r, fill):
    return f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r:.2f}" fill="{fill}"/>'


def globe_dots(g):
    cell = 2 / g.cells
    centres = [(i + 0.5) * cell - 1 for i in range(g.cells)]
    for y in reversed(centres):
        for x in centres:
            if math.hypot(x, y) > 1 - cell * 0.3:
                continue
            size, fill = (g.land, WHITE) if is_land(*lonlat(x, y, g)) else (g.sea, DIM)
            if size:
                yield dot(g.x + x * g.r, g.y - y * g.r, size * cell * g.r, fill)


def spike(g, degrees, height):
    dx, dy = math.cos(math.radians(degrees)), -math.sin(math.radians(degrees))
    foot, tip = g.r + 1.5, g.r + height
    x, y = g.x + tip * dx, g.y + tip * dy
    return (
        f'<path d="M{g.x + foot * dx:.2f} {g.y + foot * dy:.2f}L{x:.2f} {y:.2f}" stroke="{WHITE}" '
        f'stroke-width="{g.spike_width}" stroke-linecap="round"/>' + dot(x, y, g.spike_width * 1.1, WHITE)
    )


def tile(g, x0=0, y0=0, size=100):
    """The showcase page's globe: a dot matrix of land, with revenue spikes on a few stores."""
    parts = [
        f'<rect x="0.5" y="0.5" width="99" height="99" rx="21.5" fill="{TILE}" stroke="{EDGE_LINE}"/>',
        dot(g.x, g.y, g.r, g.disc),
        *globe_dots(g),
        *(spike(g, *s) for s in g.spikes),
    ]
    return f'<g transform="translate({x0} {y0}) scale({size / 100})">{"".join(parts)}</g>'


def word(x, y, fg, size=64):
    return (
        f'<text x="{x}" y="{y}" font-family="Segoe UI, Helvetica, Arial, sans-serif" font-weight="700" '
        f'font-size="{size}" letter-spacing="-1.5" fill="{fg}">Store Atlas</text>'
    )


def svg(w, h, body):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">{body}</svg>'


def lockup(fg):
    return svg(510, 130, tile(LOGO, 5, 5, 120) + word(150, 88, fg, size=68))


ASSETS = {
    "icon.svg": svg(100, 100, tile(ICON)),
    "logo.svg": svg(100, 100, tile(LOGO)),
    "logo-full-light-bg.svg": lockup(FG_LIGHT),
    "logo-full-dark-bg.svg": lockup(FG_DARK),
    "wordmark-light-bg.svg": svg(420, 90, word(0, 66, FG_LIGHT)),
    "wordmark-dark-bg.svg": svg(420, 90, word(0, 66, FG_DARK)),
}
PNGS = {  # png name: (svg, width, height)
    "icon.png": ("icon.svg", 512, 512),
    "icon-512.png": ("icon.svg", 512, 512),
    "icon-192.png": ("icon.svg", 192, 192),
    "icon-32.png": ("icon.svg", 32, 32),
    "logo.png": ("logo.svg", 512, 512),
    "logo-full-light-bg.png": ("logo-full-light-bg.svg", 1020, 260),
    "logo-full-dark-bg.png": ("logo-full-dark-bg.svg", 1020, 260),
    "wordmark-light-bg.png": ("wordmark-light-bg.svg", 840, 180),
    "wordmark-dark-bg.png": ("wordmark-dark-bg.svg", 840, 180),
}


def render(svg_text, w, h, out):
    with tempfile.TemporaryDirectory() as tmp:
        page = pathlib.Path(tmp, "p.html")
        page.write_text(
            f'<html><body style="margin:0;background:transparent">'
            f"{svg_text.replace('<svg ', f'<svg style="display:block;width:{w}px;height:{h}px" ', 1)}</body></html>",
            encoding="utf-8",
        )
        subprocess.run(
            [
                EDGE,
                "--headless",
                "--disable-gpu",
                "--hide-scrollbars",
                "--default-background-color=00000000",
                f"--window-size={w},{h}",
                f"--screenshot={out}",
                page.as_uri(),
            ],
            check=True,
            capture_output=True,
        )


def main():
    for name, text in ASSETS.items():
        (OUT / name).write_text(text, encoding="utf-8")
    for png, (src, w, h) in PNGS.items():
        render(ASSETS[src], w, h, OUT / png)
    Image.open(OUT / "icon-512.png").save(OUT / "favicon.ico", sizes=[(16, 16), (32, 32), (48, 48)])
    print("built", len(ASSETS), "svg,", len(PNGS), "png, favicon.ico")


if __name__ == "__main__":
    main()

"""PROTOTYPE, throwaway. Three Store Atlas marks, drawn from the same land.json as the globe.

Run: python showcase/prototype/marks.py   (writes marks/<variant>-*.svg)
"""

import json
import math
import pathlib

HERE = pathlib.Path(__file__).parent
BG, INK, DIM, RED = "#0a0a0a", "#f2f2f2", "#4a4a4a", "#ff5a4f"


def land_rings():
    topo = json.loads((HERE.parent / "site/land.json").read_text())
    (sx, sy), (tx, ty) = topo["transform"]["scale"], topo["transform"]["translate"]
    arcs = []
    for arc in topo["arcs"]:
        x = y = 0
        points = []
        for dx, dy in arc:
            x, y = x + dx, y + dy
            points.append((x * sx + tx, y * sy + ty))
        arcs.append(points)
    rings = []

    def walk(g):
        if g["type"] == "GeometryCollection":
            for child in g["geometries"]:
                walk(child)
            return
        polygons = [g["arcs"]] if g["type"] == "Polygon" else g["arcs"]
        for polygon in polygons:
            for ring in polygon:
                points = []
                for i in ring:
                    points += arcs[i] if i >= 0 else arcs[~i][::-1]
                rings.append(points)

    walk(topo["objects"]["land"])
    return rings


RINGS = land_rings()


def is_land(lon, lat):
    inside = False
    for ring in RINGS:
        for (x1, y1), (x2, y2) in zip(ring, ring[1:]):
            if (y1 > lat) != (y2 > lat) and lon < (x2 - x1) * (lat - y1) / (y2 - y1) + x1:
                inside = not inside
    return inside


def unproject(x, y, lon0, lat0):
    """Orthographic inverse; x right, y up, on the unit disc."""
    z = math.sqrt(max(0, 1 - x * x - y * y))
    p = math.radians(lat0)
    lat = math.asin(z * math.sin(p) + y * math.cos(p))
    lon = math.radians(lon0) + math.atan2(x, z * math.cos(p) - y * math.sin(p))
    return (math.degrees(lon) + 180) % 360 - 180, math.degrees(lat)


def dot(x, y, r, fill):
    return f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r:.2f}" fill="{fill}"/>'


def line(x1, y1, x2, y2, w, stroke=INK):
    return f'<path d="M{x1:.2f} {y1:.2f}L{x2:.2f} {y2:.2f}" stroke="{stroke}" stroke-width="{w}" stroke-linecap="round"/>'


def tile(body):
    return (
        f'<defs><clipPath id="t"><rect width="100" height="100" rx="22"/></clipPath></defs>'
        f'<rect width="100" height="100" rx="22" fill="{BG}"/><rect x="0.5" y="0.5" width="99" height="99" rx="21.5" fill="none" stroke="#333"/><g clip-path="url(#t)" fill="none">{body}</g>'
    )


def spike(cx, cy, r, deg, height, w, knob, foot=0):
    a = math.radians(deg)
    x1, y1 = cx + (r + foot) * math.cos(a), cy - (r + foot) * math.sin(a)
    x2, y2 = cx + (r + height) * math.cos(a), cy - (r + height) * math.sin(a)
    return line(x1, y1, x2, y2, w) + dot(x2, y2, knob, INK)


def globe(small=False):
    """A: the page's globe, reduced to a dot matrix, with store spikes."""
    cx, cy, r, n = (46, 56, 38, 7) if small else (47, 55, 34, 17)
    step, out = 2 * r / n, []
    for j in range(n):
        for i in range(n):
            x, y = (i + 0.5) * step - r, r - (j + 0.5) * step
            if math.hypot(x, y) > r - step * 0.3:
                continue
            land = is_land(*unproject(x / r, y / r, 12, 18))
            if land or not small:
                out.append(dot(cx + x, cy - y, step * (0.47 if small else 0.4 if land else 0.15), INK if land else DIM))
    for deg, height in ((45, 18),) if small else ((68, 15), (43, 21), (16, 10)):
        out.append(spike(cx, cy, r, deg, height, 7 if small else 2.8, 7.5 if small else 3.1, 1.5))
    return "".join(out)


def landing(small=False):
    """B: one row flies onto a store, one is rejected and falls away."""
    cx, cy, r = 57, 60, 25
    out = [f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{INK}"/>']
    p0, p1, p2 = (13, 80), (10, 10), (53, 31)
    steps = 5 if small else 9
    for i in range(steps):
        k = i / (steps - 1)
        x = (1 - k) ** 2 * p0[0] + 2 * k * (1 - k) * p1[0] + k * k * p2[0]
        y = (1 - k) ** 2 * p0[1] + 2 * k * (1 - k) * p1[1] + k * k * p2[1]
        out.append(dot(x, y, (2.4 if small else 1.5) + k * (3.6 if small else 3.4), INK))
    out.append(dot(86, 23, 6.6 if small else 5.6, RED))
    return "".join(out)


def columns(small=False):
    """C: a globe made of bar-chart columns, with one rejected row above the shortest."""
    cx, cy, r = 50, 50, 37
    fills = (0.55, 0.9, 0.38, 0.75) if small else (0.5, 0.72, 1, 0.42, 0.84, 0.62)
    gap = 5 if small else 3.6
    w = (2 * r - gap * (len(fills) - 1)) / len(fills)
    out = []
    for i, fill in enumerate(fills):
        x = cx - r + i * (w + gap)
        inner = max(abs(x + w / 2 - cx) - w * 0.1, 0)
        half = math.sqrt(r * r - inner * inner)
        h = 2 * half * fill
        if not small:
            out.append(f'<rect x="{x:.2f}" y="{cy - half:.2f}" width="{w:.2f}" height="{2 * half:.2f}" rx="{w / 2:.2f}" fill="#262626"/>')
        out.append(f'<rect x="{x:.2f}" y="{cy + half - h:.2f}" width="{w:.2f}" height="{h:.2f}" rx="{w / 2:.2f}" fill="{INK}"/>')
        if fill == min(fills):
            out.append(dot(x + w / 2, cy + half - h - w * 0.5 - gap * 1.2, w / 2, RED))
    return "".join(out)


def svg(w, h, body):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">{body}</svg>'


def word(x, y, size, fill, text, anchor="start"):
    return (
        f'<text x="{x}" y="{y}" font-family="Segoe UI, system-ui, sans-serif" font-weight="700" font-size="{size}" '
        f'letter-spacing="{-size * 0.025:.2f}" text-anchor="{anchor}" fill="{fill}">{text}</text>'
    )


def lockup(key, mark, ink):
    icon = lambda x, y, s: f'<g transform="translate({x} {y}) scale({s})">{mark}</g>'  # noqa: E731
    if key == "a":
        return svg(560, 130, icon(5, 5, 1.2) + word(150, 88, 68, ink, "Store Atlas"))
    if key == "b":
        return svg(400, 130, icon(5, 5, 1.2) + word(146, 60, 56, ink, "Store") + word(146, 114, 56, ink, "Atlas"))
    return svg(440, 230, icon(145, 5, 1.5) + word(220, 218, 60, ink, "Store Atlas", "middle"))


def main():
    out = HERE / "marks"
    out.mkdir(exist_ok=True)
    for key, draw in (("a", globe), ("b", landing), ("c", columns)):
        big = tile(draw())
        files = {"icon": svg(100, 100, big), "small": svg(100, 100, tile(draw(small=True)))}
        files |= {"light": lockup(key, big, "#16181d"), "dark": lockup(key, big, INK)}
        for name, text in files.items():
            (out / f"{key}-{name}.svg").write_text(text, encoding="utf-8")


main()

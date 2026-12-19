"""Build the Store Atlas brand assets (SVG + PNG + ICO) into assets/.

Run: python assets/build_brand.py   (PNG export needs Microsoft Edge installed)
"""

import pathlib
import subprocess
import tempfile

OUT = pathlib.Path(__file__).parent
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
INK, DOT, RED, FG_LIGHT, FG_DARK = "#16181d", "#eceef2", "#e63b2e", "#16181d", "#eceef2"
MASK = [
    ".xxxxx...xx.xxxxx.",
    "xxxxxx..xxxxxxxxxx",
    ".xxxxx..xxxxxxxxx.",
    "..xxx...xxxxxxxx..",
    "...xx...xxxx.xx...",
    "....xx..xxxx..x...",
    "....xxx..xxx...x..",
    "....xxx..xx...xxx.",
    ".....x...x....xxx.",
    ".....x............",
]
ICON_STORES = [(1, 9)]
LOGO_STORES = [(1, 9), (2, 3), (3, 14), (7, 15)]


def tile(stores, x0=0, y0=0, size=100):
    pad, cols, rows = 7, 18, 10
    cell = (100 - 2 * pad) / cols
    oy = 50 - rows * cell / 2
    parts = [f'<rect width="100" height="100" rx="22" fill="{INK}" stroke="#3a3d45"/>']
    for y, row in enumerate(MASK):
        for x, c in enumerate(row):
            store = (y, x) in stores
            if c != "x" and not store:
                continue
            cx, cy = pad + x * cell + cell / 2, oy + y * cell + cell / 2
            if store:
                r = cell * 0.55
                parts.append(
                    f'<rect x="{cx - r:.2f}" y="{cy - r:.2f}" width="{2 * r:.2f}" height="{2 * r:.2f}" '
                    f'rx="{r * 0.25:.2f}" fill="{RED}"/>'
                )
            else:
                parts.append(f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{cell * 0.36:.2f}" fill="{DOT}"/>')
    s = size / 100
    return f'<g transform="translate({x0} {y0}) scale({s})">{"".join(parts)}</g>'


def word(x, y, fg, size=64):
    return (
        f'<text x="{x}" y="{y}" font-family="Segoe UI, Helvetica, Arial, sans-serif" font-weight="700" '
        f'font-size="{size}" letter-spacing="-1"><tspan fill="{fg}">Store</tspan> '
        f'<tspan fill="{RED}">Atlas</tspan></text>'
    )


def svg(w, h, body):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">{body}</svg>'


ASSETS = {
    "icon.svg": svg(100, 100, tile(ICON_STORES)),
    "logo.svg": svg(100, 100, tile(LOGO_STORES)),
    "logo-full-light-bg.svg": svg(
        440,
        250,
        tile(LOGO_STORES, 145, 10, 150) + word(220, 232, FG_LIGHT).replace("<text", '<text text-anchor="middle"'),
    ),
    "logo-full-dark-bg.svg": svg(
        440,
        250,
        tile(LOGO_STORES, 145, 10, 150) + word(220, 232, FG_DARK).replace("<text", '<text text-anchor="middle"'),
    ),
    "wordmark-light-bg.svg": svg(420, 90, word(0, 66, FG_LIGHT)),
    "wordmark-dark-bg.svg": svg(420, 90, word(0, 66, FG_DARK)),
}
PNGS = {  # png name: (svg, width, height)
    "icon.png": ("icon.svg", 512, 512),
    "icon-512.png": ("icon.svg", 512, 512),
    "icon-192.png": ("icon.svg", 192, 192),
    "icon-32.png": ("icon.svg", 32, 32),
    "logo.png": ("logo.svg", 512, 512),
    "logo-full-light-bg.png": ("logo-full-light-bg.svg", 880, 500),
    "logo-full-dark-bg.png": ("logo-full-dark-bg.svg", 880, 500),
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
    from PIL import Image  # only the PNG export needs Pillow

    for name, text in ASSETS.items():
        (OUT / name).write_text(text, encoding="utf-8")
    for png, (src, w, h) in PNGS.items():
        render(ASSETS[src], w, h, OUT / png)
    Image.open(OUT / "icon-512.png").save(OUT / "favicon.ico", sizes=[(16, 16), (32, 32), (48, 48)])
    print("built", len(ASSETS), "svg,", len(PNGS), "png, favicon.ico")


if __name__ == "__main__":
    main()

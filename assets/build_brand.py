"""Build the Store Atlas brand assets (SVG + PNG + ICO) into assets/.

Run: python assets/build_brand.py   (PNG export needs Microsoft Edge installed)
"""

import pathlib
import subprocess
import tempfile

from PIL import Image

OUT = pathlib.Path(__file__).parent
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
TILE, EDGE_LINE, WHITE, RED = "#0a0a0a", "#333333", "#f2f2f2", "#ff5a4f"  # the globe page's own colours
FG_LIGHT, FG_DARK = "#16181d", WHITE
ARC = (13, 80), (10, 10), (53, 31)  # start, control and end point of the row that lands on the globe
# (dots on the arc, radius of the first dot, radius added by the last one, radius of the rejected row)
LOGO_DOTS = (9, 1.5, 3.4, 5.6)
ICON_DOTS = (5, 2.4, 3.6, 6.6)  # fewer and larger, so a 16 px tab icon stays readable


def dot(x, y, r, fill):
    return f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r:.2f}" fill="{fill}"/>'


def tile(dots, x0=0, y0=0, size=100):
    """One row flies onto the globe; the red one is rejected, as on the showcase page."""
    n, first, growth, rejected = dots
    parts = [
        f'<rect x="0.5" y="0.5" width="99" height="99" rx="21.5" fill="{TILE}" stroke="{EDGE_LINE}"/>',
        dot(57, 60, 25, WHITE),
    ]
    for i in range(n):
        k = i / (n - 1)
        x, y = ((1 - k) ** 2 * a + 2 * k * (1 - k) * b + k * k * c for a, b, c in zip(*ARC, strict=True))
        parts.append(dot(x, y, first + k * growth, WHITE))
    parts.append(dot(86, 23, rejected, RED))
    return f'<g transform="translate({x0} {y0}) scale({size / 100})">{"".join(parts)}</g>'


def word(x, y, fg, text="Store Atlas", size=64):
    return (
        f'<text x="{x}" y="{y}" font-family="Segoe UI, Helvetica, Arial, sans-serif" font-weight="700" '
        f'font-size="{size}" letter-spacing="-1.5" fill="{fg}">{text}</text>'
    )


def lockup(fg):
    return svg(400, 130, tile(LOGO_DOTS, 5, 5, 120) + word(146, 60, fg, "Store", 56) + word(146, 114, fg, "Atlas", 56))


def svg(w, h, body):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">{body}</svg>'


ASSETS = {
    "icon.svg": svg(100, 100, tile(ICON_DOTS)),
    "logo.svg": svg(100, 100, tile(LOGO_DOTS)),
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
    "logo-full-light-bg.png": ("logo-full-light-bg.svg", 800, 260),
    "logo-full-dark-bg.png": ("logo-full-dark-bg.svg", 800, 260),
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

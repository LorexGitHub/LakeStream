import pathlib

import build_brand
import pytest

ASSETS = pathlib.Path(__file__).parent.parent / "assets"


@pytest.mark.parametrize("name", sorted(build_brand.ASSETS))
def test_svgs_match_the_committed_brand_files(name):
    assert build_brand.ASSETS[name] == (ASSETS / name).read_text(encoding="utf-8")


def test_main_writes_every_asset(tmp_path, monkeypatch):
    from PIL import Image

    def render(svg_text, w, h, out):
        Image.new("RGBA", (w, h)).save(out)

    monkeypatch.setattr(build_brand, "OUT", tmp_path)
    monkeypatch.setattr(build_brand, "render", render)
    build_brand.main()
    written = {p.name for p in tmp_path.iterdir()}
    assert written == set(build_brand.ASSETS) | set(build_brand.PNGS) | {"favicon.ico"}

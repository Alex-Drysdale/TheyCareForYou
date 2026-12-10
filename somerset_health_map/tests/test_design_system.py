"""Design-system checks (fast, no browser). Spec: docs/design-system.md.

Run with the rest of the suite. Add every new public page to DESIGN_PAGES.
"""
import pathlib
import re
from html.parser import HTMLParser

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
TOKENS = ROOT / "docs" / "design" / "tokens.css"
DESIGN_PAGES = [
    ROOT / "docs" / "design" / "reference.html",
    ROOT / "somerset_health_map" / "site" / "dossiers" / "rtt_18w.html",
    ROOT / "somerset_health_map" / "site" / "index.html",
    ROOT / "somerset_health_map" / "site" / "metrics" / "index.html",
    ROOT / "somerset_health_map" / "site" / "reports" / "index.html",
    ROOT / "somerset_health_map" / "site" / "reports" / "2026-12-rtt-gap-report.html",
    ROOT / "somerset_health_map" / "review" / "claims.html",  # Alex's claim review (not public)
    # add dossier and report pages here as they're built
]

# text colour token, background token: every pairing that the system allows
TEXT_PAIRS = [
    ("--ink", "--paper"),
    ("--ink-muted", "--paper"),
    ("--on-ink", "--ink"),
    ("--on-ink-muted", "--ink"),
]
HEX = re.compile(r"#(?:[0-9a-fA-F]{3}){1,2}\b")
RGB = re.compile(r"\brgba?\(", re.I)


def tokens():
    root = re.search(r":root\s*{(.*?)}", TOKENS.read_text(), re.S).group(1)
    return {k.strip(): v.strip() for k, v in re.findall(r"(--[\w-]+)\s*:\s*([^;]+);", root)}


def luminance(hex_colour):
    h = hex_colour.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    rgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contrast(a, b):
    hi, lo = sorted([luminance(a), luminance(b)], reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def styles_of(path):
    """CSS from <style> blocks and style="" attributes, without comments."""
    text = path.read_text()
    css = " ".join(re.findall(r"<style[^>]*>(.*?)</style>", text, re.S))
    css += " " + " ".join(re.findall(r'style="([^"]*)"', text))
    return re.sub(r"/\*.*?\*/", "", css, flags=re.S)


@pytest.mark.parametrize("fg,bg", TEXT_PAIRS)
def test_text_contrast_meets_wcag_aa(fg, bg):
    t = tokens()
    assert contrast(t[fg], t[bg]) >= 4.5, f"{fg} on {bg} is {contrast(t[fg], t[bg]):.2f}:1"


def test_tokens_have_no_nhs_blue():
    assert "005eb8" not in TOKENS.read_text().lower()


@pytest.mark.parametrize("page", DESIGN_PAGES, ids=lambda p: p.name)
def test_page_uses_tokens_only(page):
    css = styles_of(page)
    assert not HEX.findall(css), f"raw hex in {page.name}: {HEX.findall(css)[:5]}"
    assert not RGB.search(css), f"raw rgb() in {page.name}"


@pytest.mark.parametrize("page", DESIGN_PAGES, ids=lambda p: p.name)
def test_page_font_weights_and_corners(page):
    css = styles_of(page)
    weights = set(re.findall(r"font-weight\s*:\s*(\d+)", css))
    assert weights <= {"400", "500"}, f"weights {weights} in {page.name}"
    radii = re.findall(r"border-radius\s*:\s*([^;\"}]+)", css)
    assert all(r.strip() in {"0", "var(--radius)"} for r in radii), f"radius {radii} in {page.name}"


class _Figures(HTMLParser):
    def __init__(self):
        super().__init__()
        self.missing = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "data-figure" in a and not (a.get("data-source") or "").strip():
            self.missing.append(tag)


@pytest.mark.parametrize("page", DESIGN_PAGES, ids=lambda p: p.name)
def test_every_figure_has_a_source(page):
    p = _Figures()
    p.feed(page.read_text())
    assert not p.missing, f"{len(p.missing)} data-figure element(s) without data-source in {page.name}"

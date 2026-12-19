"""Design tokens and SVG primitives shared by every profile README asset.

Every asset is rendered twice, once per Theme, and the README picks the right
file with <picture> + prefers-color-scheme, which follows the GitHub theme.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Callable
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
DATA = ROOT / "data"

SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'Noto Sans', 'Noto Sans Thai', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace"

# Average glyph advance as a fraction of font size, used to size chips.
MONO_ADVANCE = 0.62
SANS_ADVANCE = 0.56

REDUCED_MOTION = "@media (prefers-reduced-motion: reduce){*{animation:none!important}}"


@dataclass(frozen=True)
class Theme:
    name: str
    surface: str
    border: str
    text: str
    muted: str
    faint: str
    grid: str
    chip_bg: str
    accents: tuple[str, str, str]
    glow_opacity: float


DARK = Theme(
    name="dark",
    surface="#0f141a",
    border="#272e38",
    text="#e6edf3",
    muted="#9198a1",
    faint="#4a525d",
    grid="#1f2630",
    chip_bg="#151b23",
    accents=("#2dd4bf", "#60a5fa", "#a78bfa"),
    glow_opacity=0.22,
)

LIGHT = Theme(
    name="light",
    surface="#ffffff",
    border="#d1d9e0",
    text="#1f2328",
    muted="#59636e",
    faint="#9aa4af",
    grid="#e9edf1",
    chip_bg="#f6f8fa",
    accents=("#0d9488", "#2563eb", "#7c3aed"),
    glow_opacity=0.10,
)

THEMES = (DARK, LIGHT)


def esc(text: str) -> str:
    """Escape text for use inside SVG element content or attributes."""
    return escape(str(text), {'"': "&quot;"})


def load_json(name: str) -> dict | list:
    with open(DATA / name, encoding="utf-8") as handle:
        return json.load(handle)


def text_width(text: str, size: float, mono: bool = False) -> float:
    advance = MONO_ADVANCE if mono else SANS_ADVANCE
    return len(text) * size * advance


def base_style(theme: Theme, extra: str = "") -> str:
    return (
        f".sans{{font-family:{SANS}}}.mono{{font-family:{MONO}}}"
        f".t{{fill:{theme.text}}}.m{{fill:{theme.muted}}}.f{{fill:{theme.faint}}}"
        f"{extra}{REDUCED_MOTION}"
    )


def accent_gradient(gid: str, theme: Theme, user_space: tuple[float, float] | None = None) -> str:
    """Horizontal three-stop accent gradient; pass user_space=(x1, x2) for strokes on paths."""
    a, b, c = theme.accents
    if user_space:
        attrs = f'gradientUnits="userSpaceOnUse" x1="{user_space[0]}" y1="0" x2="{user_space[1]}" y2="0"'
    else:
        attrs = 'x1="0" y1="0" x2="1" y2="0"'
    return (
        f'<linearGradient id="{gid}" {attrs}>'
        f'<stop offset="0" stop-color="{a}"/><stop offset="0.5" stop-color="{b}"/>'
        f'<stop offset="1" stop-color="{c}"/></linearGradient>'
    )


def document(width: int, height: int, title: str, style: str, defs: str, body: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-labelledby="title">'
        f'<title id="title">{esc(title)}</title>'
        f"<style>{style}</style><defs>{defs}</defs>{body}</svg>\n"
    )


def frame(width: int, height: int, theme: Theme, radius: int = 16) -> str:
    return (
        f'<rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="{radius}" '
        f'fill="{theme.surface}" stroke="{theme.border}"/>'
    )


def chip(x: float, y: float, label: str, theme: Theme, size: int = 14, accent: str | None = None) -> tuple[str, float]:
    """A rounded label. Returns (svg, width) so callers can lay chips out in a row."""
    pad = size * 0.9
    width = text_width(label, size, mono=True) + pad * 2
    height = size * 2.1
    if accent:
        fill = f'fill="{accent}" fill-opacity="0.12" stroke="{accent}" stroke-opacity="0.45"'
        text_attrs = f'class="mono" fill="{accent}"'
    else:
        fill = f'fill="{theme.chip_bg}" stroke="{theme.border}"'
        text_attrs = 'class="mono m"'
    svg = (
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{width:.1f}" height="{height:.1f}" rx="{height / 2:.1f}" {fill}/>'
        f'<text x="{x + pad:.1f}" y="{y + height / 2 + size * 0.36:.1f}" '
        f'font-size="{size}" {text_attrs}>{esc(label)}</text>'
    )
    return svg, width


def icon(path: str, x: float, y: float, size: float, fill: str) -> str:
    """Place a 24x24 simple-icons path at (x, y) scaled to size."""
    scale = size / 24
    return f'<path transform="translate({x:.1f} {y:.1f}) scale({scale:.4f})" d="{path}" fill="{fill}"/>'


def write_variants(name: str, render: Callable[[Theme], str]) -> list[Path]:
    ASSETS.mkdir(exist_ok=True)
    written = []
    for theme in THEMES:
        target = ASSETS / f"{name}-{theme.name}.svg"
        target.write_text(render(theme), encoding="utf-8")
        written.append(target)
    return written

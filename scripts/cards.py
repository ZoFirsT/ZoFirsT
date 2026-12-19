"""Featured project cards, one SVG per project, laid out two per row in the README."""
from __future__ import annotations

from svgkit import Theme, base_style, chip, document, esc, frame

WIDTH, HEIGHT = 560, 250
PAD = 32
MAX_LINE_CHARS = 50
CHIP_Y = 186


def _arrow(theme: Theme) -> str:
    x, y = WIDTH - PAD - 14, PAD + 2
    return (
        f'<path d="M{x},{y + 14} L{x + 14},{y} M{x + 4},{y} L{x + 14},{y} L{x + 14},{y + 10}" '
        f'fill="none" stroke="{theme.muted}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>'
    )


def _chips(project: dict, theme: Theme, accent: str) -> str:
    parts = []
    x = PAD
    svg, width = chip(x, CHIP_Y, project["metric"], theme, size=14, accent=accent)
    parts.append(svg)
    x += width + 10
    for label in project["stack"]:
        svg, width = chip(x, CHIP_Y, label, theme, size=14)
        if x + width > WIDTH - PAD:
            break
        parts.append(svg)
        x += width + 10
    return "".join(parts)


def render_card(project: dict, index: int, theme: Theme) -> str:
    accent = theme.accents[index % 3]
    lines = "".join(
        f'<text class="sans m" x="{PAD}" y="{124 + i * 27}" font-size="18">{esc(line)}</text>'
        for i, line in enumerate(project["lines"])
    )
    defs = (
        f'<radialGradient id="g" cx="1" cy="0" r="0.9"><stop offset="0" stop-color="{accent}" '
        f'stop-opacity="{theme.glow_opacity}"/><stop offset="1" stop-color="{accent}" stop-opacity="0"/></radialGradient>'
        f'<clipPath id="c"><rect width="{WIDTH}" height="{HEIGHT}" rx="14"/></clipPath>'
    )
    body = (
        frame(WIDTH, HEIGHT, theme, radius=14)
        + f'<rect width="{WIDTH}" height="{HEIGHT}" fill="url(#g)" clip-path="url(#c)"/>'
        + f'<rect x="{PAD}" y="0" width="56" height="3" rx="1.5" fill="{accent}"/>'
        + f'<text class="mono" x="{PAD}" y="{PAD + 14}" font-size="13" letter-spacing="1.6" '
        f'fill="{accent}">{esc(project["category"])}</text>'
        + _arrow(theme)
        + f'<text class="sans t" x="{PAD - 1}" y="88" font-size="28" font-weight="700" '
        f'letter-spacing="-0.4">{esc(project["repo"])}</text>'
        + lines
        + _chips(project, theme, accent)
    )
    title = f'{project["repo"]}: {" ".join(project["lines"])}'
    return document(WIDTH, HEIGHT, title, base_style(theme), defs, body)


def validate(projects: list[dict]) -> None:
    for project in projects:
        for line in project["lines"]:
            if len(line) > MAX_LINE_CHARS:
                raise ValueError(f'{project["repo"]}: line over {MAX_LINE_CHARS} chars: {line!r}')
        if len(project["lines"]) != 2:
            raise ValueError(f'{project["repo"]}: needs exactly 2 description lines')

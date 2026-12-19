"""Toolbox grid: one row per category, monochrome icon tiles with labels."""
from __future__ import annotations

from svgkit import Theme, base_style, document, esc, frame, icon, load_json

# (row label, [(icon slug or text mark, display label)])
ROWS = (
    ("LANGUAGES", [("go", "Go"), ("typescript", "TypeScript"), ("python", "Python"),
                   ("rust", "Rust"), ("swift", "Swift"), ("javascript", "JavaScript")]),
    ("CLOUD & INFRA", [("text:aws", "AWS"), ("cloudflare", "Cloudflare"), ("kubernetes", "Kubernetes"),
                       ("docker", "Docker"), ("helm", "Helm"), ("proxmox", "Proxmox"),
                       ("linux", "Linux"), ("githubactions", "Actions")]),
    ("WEB & APPS", [("nextdotjs", "Next.js"), ("react", "React"), ("nodedotjs", "Node.js"),
                    ("fastapi", "FastAPI"), ("flutter", "Flutter"), ("redis", "Redis"),
                    ("prometheus", "Prometheus")]),
    ("AI & VISION", [("claude", "Claude Code"), ("ollama", "Ollama"), ("pytorch", "PyTorch"),
                     ("opencv", "OpenCV")]),
)

WIDTH = 1200
ROW_HEIGHT = 128
TOP = 28
TILE = 64
PITCH = 112
FIRST_TILE_X = 250
ICON_SIZE = 30


def _tile(slug: str, label: str, x: float, y: float, theme: Theme, icons: dict) -> str:
    tile = (
        f'<rect x="{x}" y="{y}" width="{TILE}" height="{TILE}" rx="16" '
        f'fill="{theme.chip_bg}" stroke="{theme.border}"/>'
    )
    if slug.startswith("text:"):
        mark = (
            f'<text class="sans t" x="{x + TILE / 2}" y="{y + TILE / 2 + 7}" font-size="21" '
            f'font-weight="800" text-anchor="middle" letter-spacing="-0.5">{esc(slug[5:])}</text>'
        )
    else:
        offset = (TILE - ICON_SIZE) / 2
        mark = icon(icons[slug]["path"], x + offset, y + offset, ICON_SIZE, theme.text)
    caption = (
        f'<text class="sans m" x="{x + TILE / 2}" y="{y + TILE + 26}" font-size="15" '
        f'text-anchor="middle">{esc(label)}</text>'
    )
    return tile + mark + caption


def _row(index: int, label: str, items: list, theme: Theme, icons: dict) -> str:
    y = TOP + index * ROW_HEIGHT
    accent = theme.accents[index % 3]
    header = (
        f'<circle cx="44" cy="{y + TILE / 2}" r="4" fill="{accent}"/>'
        f'<text class="mono m" x="60" y="{y + TILE / 2 + 5}" font-size="14" letter-spacing="1.6">{esc(label)}</text>'
    )
    tiles = "".join(
        _tile(slug, name, FIRST_TILE_X + i * PITCH, y, theme, icons) for i, (slug, name) in enumerate(items)
    )
    divider = ""
    if index < len(ROWS) - 1:
        line_y = y + ROW_HEIGHT - 14
        divider = (
            f'<line x1="40" y1="{line_y}" x2="{WIDTH - 40}" y2="{line_y}" stroke="{theme.grid}" '
            'stroke-dasharray="2 6" stroke-linecap="round"/>'
        )
    return header + tiles + divider


def height() -> int:
    return TOP + len(ROWS) * ROW_HEIGHT - 4


def render(theme: Theme) -> str:
    icons = load_json("icons.json")
    rows = "".join(_row(i, label, items, theme, icons) for i, (label, items) in enumerate(ROWS))
    names = ", ".join(name for _, items in ROWS for _, name in items)
    return document(WIDTH, height(), f"Toolbox: {names}", base_style(theme), "", frame(WIDTH, height(), theme) + rows)

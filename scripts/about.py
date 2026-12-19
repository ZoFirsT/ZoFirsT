"""About strip: four quick facts in columns, matching the card design."""
from __future__ import annotations

from svgkit import Theme, base_style, document, esc, frame

WIDTH, HEIGHT = 1200, 132
PAD = 36

FACTS = (
    ("NOW", "Running StratusOne", "building its internal platform"),
    ("FOCUS", "Serverless & GitOps", "AWS · Cloudflare · Kubernetes"),
    ("LAB", "Proxmox homelab", "78 Gbps fabric · CPU LLMs"),
    ("BASED IN", "Bangkok, Thailand", "UTC+7 · Thai & English"),
)


def alt_text() -> str:
    return "; ".join(f"{label.title()}: {title}, {sub}" for label, title, sub in FACTS)


def render(theme: Theme) -> str:
    column = (WIDTH - PAD * 2) / len(FACTS)
    parts = [frame(WIDTH, HEIGHT, theme)]
    for i, (label, title, sub) in enumerate(FACTS):
        x = PAD + i * column
        accent = theme.accents[i % 3]
        if i:
            parts.append(f'<line x1="{x - 20:.1f}" y1="30" x2="{x - 20:.1f}" y2="{HEIGHT - 30}" stroke="{theme.grid}"/>')
        parts.append(
            f'<text class="mono" x="{x:.1f}" y="44" font-size="13" letter-spacing="1.6" fill="{accent}">{esc(label)}</text>'
            f'<text class="sans t" x="{x:.1f}" y="76" font-size="21" font-weight="700" letter-spacing="-0.2">{esc(title)}</text>'
            f'<text class="sans m" x="{x:.1f}" y="102" font-size="15">{esc(sub)}</text>'
        )
    return document(WIDTH, HEIGHT, alt_text(), base_style(theme), "", "".join(parts))

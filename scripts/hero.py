"""Hero banner: identity on the left, an animated infrastructure topology on the right."""
from __future__ import annotations

from svgkit import Theme, accent_gradient, base_style, document, esc, frame, text_width

WIDTH, HEIGHT = 1200, 392
HUB = (985, 214)
CYCLE_SECONDS = 16

PHRASES = (
    "Serverless platforms on AWS & Cloudflare",
    "A homelab network pushed from 19 to 78 Gbps",
    "Local-first AI that runs where the data is",
    "Developer tools built around Claude Code",
)

# (label, x, y) of each satellite node around the hub.
NODES = (
    ("cloudflare", 875, 92),
    ("aws", 1112, 104),
    ("claude", 828, 214),
    ("k8s", 1128, 236),
    ("homelab", 872, 336),
    ("llm", 1078, 344),
)


def _defs(theme: Theme) -> str:
    a1, a2, a3 = theme.accents
    return (
        accent_gradient("acc", theme)
        + accent_gradient("link", theme, user_space=(800, 1160))
        + '<pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse">'
        f'<circle cx="1.5" cy="1.5" r="1.2" fill="{theme.grid}"/></pattern>'
        '<radialGradient id="fade" cx="0.78" cy="0.5" r="0.62">'
        '<stop offset="0" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>'
        f'<mask id="dotmask"><rect width="{WIDTH}" height="{HEIGHT}" fill="url(#fade)"/></mask>'
        '<filter id="blur" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="70"/></filter>'
        f'<clipPath id="card"><rect width="{WIDTH}" height="{HEIGHT}" rx="16"/></clipPath>'
    )


def _style(theme: Theme) -> str:
    step = CYCLE_SECONDS / len(PHRASES)
    # Start one second into the cycle so the very first frame already shows a phrase,
    # even where a renderer freezes the animation at t=0.
    phrase_delays = "".join(f".p{i}{{animation-delay:{i * step - 1}s}}" for i in range(len(PHRASES)))
    return base_style(
        theme,
        ".p{opacity:0;animation:rotate %ss ease-in-out infinite both}.p0{opacity:1}%s"
        "@keyframes rotate{0%%{opacity:0;transform:translateY(10px)}4%%{opacity:1;transform:translateY(0)}"
        "21%%{opacity:1;transform:translateY(0)}25%%{opacity:0;transform:translateY(-10px)}100%%{opacity:0}}"
        ".flow{stroke-dasharray:16 260;animation:flow 3.2s linear infinite}"
        "@keyframes flow{from{stroke-dashoffset:276}to{stroke-dashoffset:0}}"
        ".ring{transform-origin:%spx %spx;animation:ring 3.6s ease-out infinite}"
        "@keyframes ring{0%%{transform:scale(1);opacity:.55}100%%{transform:scale(2.3);opacity:0}}"
        ".live{animation:live 2s ease-in-out infinite}@keyframes live{50%%{opacity:.25}}"
        % (CYCLE_SECONDS, phrase_delays, HUB[0], HUB[1]),
    )


def _backdrop(theme: Theme) -> str:
    a1, a2, a3 = theme.accents
    glow = theme.glow_opacity
    return (
        '<g clip-path="url(#card)">'
        f'<rect width="{WIDTH}" height="{HEIGHT}" fill="url(#dots)" mask="url(#dotmask)"/>'
        f'<circle cx="1040" cy="90" r="170" fill="{a2}" opacity="{glow}" filter="url(#blur)"/>'
        f'<circle cx="900" cy="340" r="150" fill="{a3}" opacity="{glow * 0.8}" filter="url(#blur)"/>'
        f'<circle cx="120" cy="40" r="140" fill="{a1}" opacity="{glow * 0.55}" filter="url(#blur)"/>'
        "</g>"
    )


def _identity(theme: Theme) -> str:
    a1 = theme.accents[0]
    phrases = "".join(
        f'<text class="sans t p p{i}" x="64" y="334" font-size="23">{esc(text)}</text>'
        for i, text in enumerate(PHRASES)
    )
    return (
        f'<circle class="live" cx="70" cy="80" r="5" fill="{a1}"/>'
        '<text class="mono m" x="86" y="85" font-size="15">~/zofirst · Bangkok, Thailand · UTC+7</text>'
        '<text class="sans t" x="62" y="168" font-size="54" font-weight="700" letter-spacing="-1">'
        "Thanatcha Saleekongchai</text>"
        '<text class="sans" x="64" y="214" font-size="27" font-weight="600" fill="url(#acc)">'
        "Software &amp; Infrastructure Engineer</text>"
        '<text class="sans m" x="64" y="250" font-size="19">Founder @ StratusOne</text>'
        f'<text class="mono" x="64" y="298" font-size="13" letter-spacing="2" fill="{a1}">CURRENTLY BUILDING</text>'
        f"{phrases}"
    )


def _link_path(x: float, y: float) -> str:
    hx, hy = HUB
    mx = (hx + x) / 2
    return f"M{hx},{hy} C{mx},{hy} {mx},{y} {x},{y}"


def _node(label: str, x: float, y: float, theme: Theme, index: int) -> str:
    width = text_width(label, 14, mono=True) + 40
    left = x - width / 2
    accent = theme.accents[index % 3]
    return (
        f'<rect x="{left:.1f}" y="{y - 17}" width="{width:.1f}" height="34" rx="17" '
        f'fill="{theme.chip_bg}" stroke="{theme.border}"/>'
        f'<circle cx="{left + 16:.1f}" cy="{y}" r="4" fill="{accent}"/>'
        f'<text class="mono t" x="{left + 28:.1f}" y="{y + 5}" font-size="14">{esc(label)}</text>'
    )


def _topology(theme: Theme) -> str:
    hx, hy = HUB
    links = []
    for i, (_, x, y) in enumerate(NODES):
        path = _link_path(x, y)
        links.append(f'<path d="{path}" fill="none" stroke="{theme.faint}" stroke-opacity="0.55" stroke-width="1.4"/>')
        links.append(
            f'<path class="flow" style="animation-delay:{i * 0.55:.2f}s" d="{path}" fill="none" '
            'stroke="url(#link)" stroke-width="2.4" stroke-linecap="round"/>'
        )
    nodes = "".join(_node(label, x, y, theme, i) for i, (label, x, y) in enumerate(NODES))
    hub = (
        f'<circle class="ring" cx="{hx}" cy="{hy}" r="38" fill="none" stroke="url(#link)" stroke-width="1.5"/>'
        f'<circle class="ring" style="animation-delay:1.8s" cx="{hx}" cy="{hy}" r="38" fill="none" '
        'stroke="url(#link)" stroke-width="1.5"/>'
        f'<circle cx="{hx}" cy="{hy}" r="38" fill="{theme.surface}" stroke="url(#link)" stroke-width="2"/>'
        f'<text class="mono" x="{hx}" y="{hy + 8}" font-size="22" font-weight="700" text-anchor="middle" '
        'fill="url(#acc)">&gt;_</text>'
    )
    return "".join(links) + nodes + hub


def render(theme: Theme) -> str:
    body = frame(WIDTH, HEIGHT, theme) + _backdrop(theme) + _identity(theme) + _topology(theme)
    title = "Thanatcha Saleekongchai — Software & Infrastructure Engineer, Founder @ StratusOne"
    return document(WIDTH, HEIGHT, title, _style(theme), _defs(theme), body)

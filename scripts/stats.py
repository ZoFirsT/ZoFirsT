"""Activity card: KPIs, a 52-week contribution curve and a top-language bar.

Run in GitHub Actions with GITHUB_TOKEN; only public data is read.
"""
from __future__ import annotations

import json
import math
import os
import sys
import urllib.request
from dataclasses import dataclass
from datetime import date, datetime, timezone

from svgkit import Theme, accent_gradient, base_style, document, esc, frame, write_variants

API_URL = "https://api.github.com/graphql"
TIMEOUT_SECONDS = 30
TOP_LANGUAGES = 6
OTHER_COLOR = "#8b949e"

WIDTH, HEIGHT = 1200, 470
PAD = 40
CHART_TOP, CHART_HEIGHT = 190, 140
BAR_Y = 396

QUERY = """
query($login: String!) {
  user(login: $login) {
    repositories(ownerAffiliations: OWNER, privacy: PUBLIC, isFork: false, first: 100) {
      totalCount
      nodes {
        isArchived
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name color } }
        }
      }
    }
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      contributionCalendar { totalContributions weeks { contributionDays { date contributionCount } } }
    }
  }
}
"""


@dataclass(frozen=True)
class Language:
    name: str
    color: str
    share: float


@dataclass(frozen=True)
class Summary:
    contributions: int
    commits: int
    public_repos: int
    longest_streak: int
    current_streak: int
    weekly: tuple[int, ...]
    week_starts: tuple[str, ...]
    languages: tuple[Language, ...]
    updated: str


# ---------- fetching ----------

def fetch(login: str, token: str) -> dict:
    payload = json.dumps({"query": QUERY, "variables": {"login": login}}).encode()
    request = urllib.request.Request(
        API_URL,
        data=payload,
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json", "User-Agent": "profile-stats"},
    )
    with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
        body = json.load(response)
    if body.get("errors"):
        raise RuntimeError(f"GraphQL errors: {body['errors']}")
    user = body.get("data", {}).get("user")
    if not user:
        raise RuntimeError(f"user {login!r} not found")
    return user


# ---------- pure computation ----------

def streaks(counts: list[int]) -> tuple[int, int]:
    """Return (longest, current) runs of days with at least one contribution.

    The current streak survives an empty last day, since today may not be over.
    """
    longest = run = 0
    for count in counts:
        run = run + 1 if count > 0 else 0
        longest = max(longest, run)
    trimmed = counts[:-1] if counts and counts[-1] == 0 else counts
    current = 0
    for count in reversed(trimmed):
        if count == 0:
            break
        current += 1
    return longest, current


def aggregate_languages(repos: list[dict], top: int = TOP_LANGUAGES) -> tuple[Language, ...]:
    """Share of bytes per language across active (non-archived) repos, top N plus Other."""
    totals: dict[str, int] = {}
    colors: dict[str, str] = {}
    for repo in repos:
        if repo.get("isArchived"):
            continue
        for edge in repo["languages"]["edges"]:
            name = edge["node"]["name"]
            totals[name] = totals.get(name, 0) + edge["size"]
            colors[name] = edge["node"]["color"] or OTHER_COLOR
    grand = sum(totals.values())
    if grand == 0:
        return ()
    ranked = sorted(totals.items(), key=lambda item: item[1], reverse=True)
    head = [Language(name, colors[name], size / grand) for name, size in ranked[:top]]
    rest = sum(size for _, size in ranked[top:])
    if rest:
        head.append(Language("Other", OTHER_COLOR, rest / grand))
    return tuple(head)


def summarize(user: dict, today: date) -> Summary:
    calendar = user["contributionsCollection"]["contributionCalendar"]
    weeks = calendar["weeks"]
    days = [day["contributionCount"] for week in weeks for day in week["contributionDays"]]
    longest, current = streaks(days)
    repos = user["repositories"]
    return Summary(
        contributions=calendar["totalContributions"],
        commits=user["contributionsCollection"]["totalCommitContributions"],
        public_repos=repos["totalCount"],
        longest_streak=longest,
        current_streak=current,
        weekly=tuple(sum(d["contributionCount"] for d in w["contributionDays"]) for w in weeks),
        week_starts=tuple(w["contributionDays"][0]["date"] for w in weeks),
        languages=aggregate_languages(repos["nodes"]),
        updated=today.isoformat(),
    )


# ---------- rendering ----------

def curve_points(values: tuple[int, ...], left: float, width: float, top: float, height: float) -> list[tuple[float, float]]:
    if not values:
        return []
    # sqrt scale keeps quiet weeks visible next to a single busy one
    peak = math.sqrt(max(values)) or 1
    step = width / max(len(values) - 1, 1)
    return [(left + i * step, top + height - (math.sqrt(v) / peak) * height) for i, v in enumerate(values)]


def smooth_path(points: list[tuple[float, float]]) -> str:
    """Quadratic smoothing through midpoints, so the curve never overshoots the data."""
    if not points:
        return ""
    path = [f"M{points[0][0]:.1f},{points[0][1]:.1f}"]
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        path.append(f"Q{x0:.1f},{y0:.1f} {(x0 + x1) / 2:.1f},{(y0 + y1) / 2:.1f}")
    path.append(f"L{points[-1][0]:.1f},{points[-1][1]:.1f}")
    return " ".join(path)


def _kpis(summary: Summary, theme: Theme) -> str:
    items = (
        (f"{summary.contributions:,}", "CONTRIBUTIONS · 12 MO"),
        (f"{summary.commits:,}", "COMMITS · 12 MO"),
        (f"{summary.longest_streak}", "LONGEST STREAK · DAYS"),
        (f"{summary.public_repos}", "PUBLIC REPOSITORIES"),
    )
    column = (WIDTH - PAD * 2) / len(items)
    parts = []
    for i, (value, label) in enumerate(items):
        x = PAD + i * column
        paint = 'class="sans" fill="url(#acc)"' if i == 0 else 'class="sans t"'
        parts.append(
            f'<text {paint} x="{x}" y="96" font-size="46" font-weight="700" letter-spacing="-1">{esc(value)}</text>'
            f'<text class="mono m" x="{x + 2}" y="128" font-size="13" letter-spacing="1.4">{esc(label)}</text>'
        )
        if i:
            parts.append(f'<line x1="{x - 24}" y1="58" x2="{x - 24}" y2="132" stroke="{theme.grid}"/>')
    return "".join(parts)


def _month_labels(summary: Summary) -> str:
    labels, last_month = [], None
    count = len(summary.week_starts)
    step = (WIDTH - PAD * 2) / max(count - 1, 1)
    for i, start in enumerate(summary.week_starts):
        month = start[:7]
        if month != last_month and 0 < i < count - 2:
            name = datetime.strptime(start, "%Y-%m-%d").strftime("%b")
            labels.append(f'<text class="mono f" x="{PAD + i * step:.1f}" y="{CHART_TOP + CHART_HEIGHT + 24}" font-size="12">{name}</text>')
        last_month = month
    return "".join(labels)


def _chart(summary: Summary, theme: Theme) -> str:
    points = curve_points(summary.weekly, PAD, WIDTH - PAD * 2, CHART_TOP, CHART_HEIGHT)
    if not points:
        return ""
    line = smooth_path(points)
    base = CHART_TOP + CHART_HEIGHT
    area = f"{line} L{points[-1][0]:.1f},{base} L{points[0][0]:.1f},{base} Z"
    grid = "".join(
        f'<line x1="{PAD}" y1="{CHART_TOP + CHART_HEIGHT * f:.1f}" x2="{WIDTH - PAD}" y2="{CHART_TOP + CHART_HEIGHT * f:.1f}" '
        f'stroke="{theme.grid}" stroke-dasharray="2 6"/>'
        for f in (0, 0.5, 1)
    )
    peak_x, peak_y = min(points, key=lambda p: p[1])
    return (
        grid
        + f'<path d="{area}" fill="url(#area)"/>'
        + f'<path d="{line}" fill="none" stroke="url(#acc)" stroke-width="2.6" '
        'stroke-linecap="round" stroke-linejoin="round"/>'
        + f'<circle cx="{peak_x:.1f}" cy="{peak_y:.1f}" r="4.5" fill="{theme.surface}" stroke="url(#acc)" stroke-width="2.5"/>'
        + f'<text class="mono m" x="{PAD}" y="{CHART_TOP - 16}" font-size="13" letter-spacing="1.4">WEEKLY CONTRIBUTIONS · LAST 52 WEEKS</text>'
        + _month_labels(summary)
    )


def _languages(summary: Summary, theme: Theme) -> str:
    width = WIDTH - PAD * 2
    parts = [f'<text class="mono m" x="{PAD}" y="{BAR_Y - 18}" font-size="13" letter-spacing="1.4">LANGUAGES · ACTIVE PUBLIC REPOS</text>',
             f'<clipPath id="bar"><rect x="{PAD}" y="{BAR_Y}" width="{width}" height="10" rx="5"/></clipPath><g clip-path="url(#bar)">']
    x = PAD
    for lang in summary.languages:
        seg = width * lang.share
        parts.append(f'<rect x="{x:.1f}" y="{BAR_Y}" width="{seg + 0.5:.1f}" height="10" fill="{lang.color}"/>')
        x += seg
    parts.append("</g>")
    legend_x = PAD
    for lang in summary.languages:
        label = f"{lang.name} {lang.share * 100:.1f}%"
        parts.append(
            f'<circle cx="{legend_x + 5}" cy="{BAR_Y + 37}" r="5" fill="{lang.color}"/>'
            f'<text class="sans m" x="{legend_x + 16}" y="{BAR_Y + 42}" font-size="15">{esc(label)}</text>'
        )
        legend_x += 30 + len(label) * 15 * 0.56 + 10
    return "".join(parts)


def render(summary: Summary, theme: Theme) -> str:
    a1 = theme.accents[1]
    style = base_style(theme)
    defs = (
        accent_gradient("acc", theme)
        + f'<linearGradient id="area" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{a1}" '
        f'stop-opacity="{theme.glow_opacity * 1.4:.2f}"/><stop offset="1" stop-color="{a1}" stop-opacity="0"/></linearGradient>'
    )
    body = (
        frame(WIDTH, HEIGHT, theme)
        + _kpis(summary, theme)
        + _chart(summary, theme)
        + _languages(summary, theme)
        + f'<text class="mono f" x="{WIDTH - PAD}" y="{HEIGHT - 18}" font-size="12" text-anchor="end">updated {esc(summary.updated)}</text>'
    )
    title = f"{summary.contributions} contributions and {summary.commits} commits in the last year"
    return document(WIDTH, HEIGHT, title, style, defs, body)


def main() -> int:
    token = os.environ.get("GITHUB_TOKEN")
    login = os.environ.get("GH_LOGIN", "ZoFirsT")
    if not token:
        print("GITHUB_TOKEN is not set", file=sys.stderr)
        return 1
    try:
        user = fetch(login, token)
    except Exception as error:  # surface any API or network failure with context, then fail the job
        print(f"could not fetch stats for {login}: {error}", file=sys.stderr)
        return 1
    summary = summarize(user, datetime.now(timezone.utc).date())
    for path in write_variants("stats", lambda theme: render(summary, theme)):
        print(f"wrote {path.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

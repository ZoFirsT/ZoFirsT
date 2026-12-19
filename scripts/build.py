"""Render every static asset (everything except the daily stats card)."""
from __future__ import annotations

import sys

import about
import cards
import chrome
import hero
import toolbox
from svgkit import load_json, write_variants


def build() -> list[str]:
    written = []
    written += write_variants("hero", hero.render)
    written += write_variants("about", about.render)
    written += write_variants("toolbox", toolbox.render)
    written += write_variants("footer", chrome.render_footer)

    projects = load_json("projects.json")
    cards.validate(projects)
    for index, project in enumerate(projects):
        written += write_variants(
            f"card-{project['repo']}", lambda theme, p=project, i=index: cards.render_card(p, i, theme)
        )

    for index, (slug, label) in enumerate(chrome.SECTIONS):
        written += write_variants(f"section-{slug}", lambda theme, i=index, l=label: chrome.render_section(i, l, theme))

    for name, icon_slug, label in chrome.BUTTONS:
        written += write_variants(name, lambda theme, s=icon_slug, l=label: chrome.render_button(s, l, theme)[0])
    return [path.name for path in written]


if __name__ == "__main__":
    names = build()
    print(f"wrote {len(names)} files")
    sys.exit(0)

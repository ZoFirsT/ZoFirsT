"""Tests for the profile README asset generators. Run: python3 -m unittest discover -s tests"""
from __future__ import annotations

import sys
import unittest
import xml.dom.minidom
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import about  # noqa: E402
import cards  # noqa: E402
import chrome  # noqa: E402
import hero  # noqa: E402
import stats  # noqa: E402
import toolbox  # noqa: E402
from svgkit import THEMES, chip, esc, load_json  # noqa: E402


def parses(svg: str) -> bool:
    xml.dom.minidom.parseString(svg)
    return True


def fake_user(daily: list[int]) -> dict:
    weeks = [
        {"contributionDays": [{"date": f"2026-01-{(w * 7 + d) % 28 + 1:02d}", "contributionCount": daily[w * 7 + d]}
                              for d in range(7)]}
        for w in range(len(daily) // 7)
    ]
    return {
        "repositories": {
            "totalCount": 2,
            "nodes": [
                {"isArchived": False, "stargazerCount": 1, "languages": {"edges": [
                    {"size": 300, "node": {"name": "Go", "color": "#00ADD8"}},
                    {"size": 100, "node": {"name": "Python", "color": None}}]}},
                {"isArchived": True, "stargazerCount": 0, "languages": {"edges": [
                    {"size": 9999, "node": {"name": "PHP", "color": "#4F5D95"}}]}},
            ],
        },
        "contributionsCollection": {
            "totalCommitContributions": 5,
            "totalPullRequestContributions": 1,
            "contributionCalendar": {"totalContributions": sum(daily), "weeks": weeks},
        },
    }


class SvgKitTests(unittest.TestCase):
    def test_escapes_markup_and_quotes(self):
        self.assertEqual(esc('a<b & "c"'), "a&lt;b &amp; &quot;c&quot;")

    def test_chip_width_grows_with_label(self):
        _, short = chip(0, 0, "Go", THEMES[0])
        _, long = chip(0, 0, "TypeScript", THEMES[0])
        self.assertGreater(long, short)


class StaticAssetTests(unittest.TestCase):
    def test_every_static_asset_is_valid_xml_in_both_themes(self):
        projects = load_json("projects.json")
        for theme in THEMES:
            renders = [hero.render(theme), about.render(theme), toolbox.render(theme), chrome.render_footer(theme)]
            renders += [cards.render_card(p, i, theme) for i, p in enumerate(projects)]
            renders += [chrome.render_section(i, label, theme) for i, (_, label) in enumerate(chrome.SECTIONS)]
            renders += [chrome.render_button(slug, label, theme)[0] for _, slug, label in chrome.BUTTONS]
            for svg in renders:
                self.assertTrue(parses(svg))

    def test_project_copy_fits_the_card(self):
        cards.validate(load_json("projects.json"))

    def test_validate_rejects_long_lines(self):
        bad = [{"repo": "x", "lines": ["y" * (cards.MAX_LINE_CHARS + 1), "z"]}]
        with self.assertRaises(ValueError):
            cards.validate(bad)

    def test_toolbox_icons_exist(self):
        icons = load_json("icons.json")
        for _, items in toolbox.ROWS:
            for slug, _ in items:
                if not slug.startswith("text:"):
                    self.assertIn(slug, icons)

    def test_reduced_motion_shows_first_phrase(self):
        svg = hero.render(THEMES[0])
        self.assertIn(".p0{opacity:1}", svg)
        self.assertIn("prefers-reduced-motion", svg)


class StatsTests(unittest.TestCase):
    def test_streaks_count_longest_and_current(self):
        self.assertEqual(stats.streaks([1, 1, 0, 1, 1, 1, 0]), (3, 3))
        self.assertEqual(stats.streaks([0, 0, 0]), (0, 0))
        self.assertEqual(stats.streaks([1, 0, 2, 2]), (2, 2))

    def test_languages_skip_archived_repos_and_default_color(self):
        langs = stats.aggregate_languages(fake_user([0] * 7)["repositories"]["nodes"])
        self.assertEqual([l.name for l in langs], ["Go", "Python"])
        self.assertAlmostEqual(langs[0].share, 0.75)
        self.assertEqual(langs[1].color, stats.OTHER_COLOR)

    def test_languages_group_tail_into_other(self):
        repos = [{"isArchived": False, "languages": {"edges": [
            {"size": 10 - i, "node": {"name": f"L{i}", "color": "#000"}} for i in range(8)]}}]
        langs = stats.aggregate_languages(repos, top=3)
        self.assertEqual(langs[-1].name, "Other")
        self.assertAlmostEqual(sum(l.share for l in langs), 1.0)

    def test_summary_and_render(self):
        daily = [0, 1, 2, 0, 3, 4, 5] * 4
        summary = stats.summarize(fake_user(daily), date(2026, 12, 19))
        self.assertEqual(summary.contributions, sum(daily))
        self.assertEqual(summary.weekly, (15, 15, 15, 15))
        self.assertEqual(summary.updated, "2026-12-19")
        for theme in THEMES:
            self.assertTrue(parses(stats.render(summary, theme)))

    def test_curve_handles_all_zero_weeks(self):
        points = stats.curve_points((0, 0, 0), 0, 100, 0, 50)
        self.assertEqual([y for _, y in points], [50, 50, 50])


if __name__ == "__main__":
    unittest.main()

"""robots.txt keeps AI training robots out and lets search robots in (Brent's choice, Dec 14, 2026).
The same block opens robots.txt on all four sites. Run: python3 -m unittest tests.test_robots"""
import unittest
from pathlib import Path
from urllib.robotparser import RobotFileParser

ROBOTS = Path(__file__).resolve().parent.parent / "robots.txt"
HOME = "https://clubhousetonight.com/"
TRAINING = ("GPTBot", "ClaudeBot", "CCBot", "Applebot-Extended", "Meta-ExternalAgent", "Bytespider")
SEARCH = ("Googlebot", "Bingbot", "OAI-SearchBot", "ChatGPT-User", "PerplexityBot", "Claude-SearchBot", "Claude-User",
          "Google-Extended", "Applebot", "DuckDuckBot")


class Robots(unittest.TestCase):
    def setUp(self):
        self.text = ROBOTS.read_text()
        self.rp = RobotFileParser(); self.rp.parse(self.text.splitlines())

    def test_training_robots_are_kept_out(self):
        for bot in TRAINING: self.assertFalse(self.rp.can_fetch(bot, HOME), bot)

    def test_search_robots_stay_welcome(self):
        for bot in SEARCH: self.assertTrue(self.rp.can_fetch(bot, HOME), bot)

    def test_sitemap_is_still_listed(self):
        self.assertIn("Sitemap: " + HOME + "sitemap.xml", self.text)

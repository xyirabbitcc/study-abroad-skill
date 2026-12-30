"""Distribution checks for the static quiz and previews. No network access."""
import json
from html.parser import HTMLParser
from pathlib import Path
import re
import struct
import unittest
from xml.etree import ElementTree

DOCS = Path(__file__).resolve().parents[1] / "docs"
BASE = "https://xyirabbitcc.github.io/study-abroad-skill/"


class Page(HTMLParser):
    def __init__(self, route):
        super().__init__()
        self.elements = []
        self.route = route
        self.feed((DOCS / route / "index.html").read_text(encoding="utf-8"))

    def handle_starttag(self, tag, attrs):
        self.elements.append((tag, dict(attrs)))

    def find(self, tag, **matches):
        return [a for t, a in self.elements if t == tag and
                all(a.get(k) == v for k, v in matches.items())]


class Pages(unittest.TestCase):
    def test_localized_routes(self):
        routes = ("", "en/", "quiz/", "quiz/en/")
        xml = ElementTree.parse(DOCS / "sitemap.xml")
        self.assertEqual({x.text for x in xml.findall(".//{*}loc")}, {BASE + s for s in routes})
        for route in routes:
            page = Page(route)
            self.assertEqual(page.find("link", rel="canonical")[0]["href"], BASE + route)
            alternates = {a["hreflang"]: a["href"] for a in page.find("link", rel="alternate")}
            zh = BASE + ("quiz/" if route.startswith("quiz/") else "")
            self.assertEqual(alternates, {"zh-Hans": zh, "en": zh + "en/", "x-default": zh})
            self.assertEqual(page.find("html")[0]["lang"], "en" if route.endswith("en/") else "zh-Hans")
            for el in page.find("script") + page.find("link", rel="stylesheet"):
                path = DOCS / route / (el.get("src") or el["href"])
                self.assertTrue(path.is_file() and DOCS in path.resolve().parents, path)

    def test_social_previews(self):
        for route in ("", "en/", "quiz/", "quiz/en/"):
            page = Page(route)
            url = page.find("meta", property="og:image")[0]["content"]
            preview = "preview-en.png" if route.endswith("en/") else "preview-zh.png"
            self.assertEqual(url, BASE + preview)
            data = (DOCS / preview).read_bytes()
            self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
            self.assertEqual(struct.unpack(">II", data[16:24]), (1200, 630))

    def test_quiz_answers_and_practice(self):
        source = (DOCS / "prompts.js").read_text(encoding="utf-8")
        prompts = json.loads(source.split("const prompts = ")[1].strip().rstrip(";"))
        keys = {row[0] for row in prompts}
        for route in ("quiz/", "quiz/en/"):
            page = Page(route)
            cards = page.find("article", **{"class": "question"})
            self.assertEqual([x["data-answer"] for x in cards], ["1", "2", "0"])
            self.assertEqual(len(page.find("button", **{"class": "choice"})), 9)
            dests = [a["href"].split("#")[1] for a in page.find("a") if "#" in a["href"]]
            self.assertTrue(set(dests) <= keys | {"library"})
            self.assertTrue({"cv", "rp", "interview", "pi"} <= set(dests))
            self.assertFalse(page.find("form"))

    def test_local_answers(self):
        source = (DOCS / "quiz/quiz.js").read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"localStorage|sessionStorage|innerHTML|fetch\(|XMLHttpRequest|sendBeacon", source))
        self.assertIn("navigator.clipboard.writeText(link)", source)
        self.assertIn('link[rel="canonical"]', source)


if __name__ == "__main__":
    unittest.main()

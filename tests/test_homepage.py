from html.parser import HTMLParser
from pathlib import Path
import struct
import unittest


ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "index.html"
HERO_IMAGE = ROOT / "assets/images/brand-v2/architectural-threshold.png"
HERO_WEBP = ROOT / "assets/images/brand-v2/architectural-threshold.webp"
DASHBOARD_IMAGE = ROOT / "assets/images/儀錶版.png"


class PageParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.elements = []
        self.stack = []

    def handle_starttag(self, tag, attrs):
        element = {
            "tag": tag,
            "attrs": dict(attrs),
            "text": "",
            "parent_classes": set(
                self.stack[-1]["attrs"].get("class", "").split()
            ) if self.stack else set(),
            "ancestor_classes": {
                class_name
                for ancestor in self.stack
                for class_name in ancestor["attrs"].get("class", "").split()
            },
        }
        self.elements.append(element)
        if tag not in {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}:
            self.stack.append(element)

    def handle_endtag(self, tag):
        for index in range(len(self.stack) - 1, -1, -1):
            if self.stack[index]["tag"] == tag:
                del self.stack[index:]
                break

    def handle_data(self, data):
        for element in self.stack:
            element["text"] += data


def normalized(text):
    return " ".join(text.split())


class HomepageHeroTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parser = PageParser()
        cls.parser.feed(INDEX.read_text(encoding="utf-8"))

    def test_first_screen_has_clear_message_and_primary_action(self):
        headlines = [
            normalized(element["text"])
            for element in self.parser.elements
            if element["tag"] == "h1"
        ]
        self.assertEqual(headlines, ["用ai賦能，一同邁向下個十年"])

        primary_actions = [
            element
            for element in self.parser.elements
            if element["tag"] == "a"
            and "hero-copy" in element["ancestor_classes"]
            and "primary" in element["attrs"].get("class", "").split()
        ]
        self.assertEqual(len(primary_actions), 1)
        self.assertEqual(primary_actions[0]["attrs"].get("href"), "#contact")

    def test_first_screen_keeps_only_the_primary_action(self):
        hero_action_links = [
            element
            for element in self.parser.elements
            if element["tag"] == "a"
            and "hero-copy" in element["ancestor_classes"]
            and "actions" in element["ancestor_classes"]
        ]
        self.assertEqual(len(hero_action_links), 1)
        self.assertEqual(
            normalized(hero_action_links[0]["text"]),
            "開始策略對話 →",
        )

    def test_header_navigation_has_no_visible_logo_lockup(self):
        navigation_links = [
            element["attrs"].get("href")
            for element in self.parser.elements
            if element["tag"] == "a"
            and "nav" in element["ancestor_classes"]
        ]
        self.assertEqual(
            navigation_links,
            ["#about", "#services", "#work", "#insights", "#contact"],
        )

    def test_first_screen_layers_copy_over_the_full_bleed_image(self):
        hero_stages = [
            element
            for element in self.parser.elements
            if "hero-stage" in element["attrs"].get("class", "").split()
        ]
        self.assertEqual(len(hero_stages), 1)

        hero_images = [
            element
            for element in self.parser.elements
            if element["tag"] == "img"
            and "hero-stage" in element["ancestor_classes"]
        ]
        hero_copy = [
            element
            for element in self.parser.elements
            if "hero-copy" in element["attrs"].get("class", "").split()
            and "hero-stage" in element["ancestor_classes"]
        ]
        self.assertEqual(len(hero_images), 1)
        self.assertEqual(len(hero_copy), 1)

    def test_first_screen_uses_meaningful_brand_image_and_three_step_method(self):
        hero_images = [
            element
            for element in self.parser.elements
            if element["tag"] == "img"
            and "hero-media" in element["ancestor_classes"]
        ]
        self.assertEqual(len(hero_images), 1)
        self.assertEqual(
            hero_images[0]["attrs"].get("src"),
            "assets/images/brand-v2/architectural-threshold.png",
        )
        self.assertIn("建築門洞", hero_images[0]["attrs"].get("alt", ""))

        method_steps = [
            normalized(element["text"])
            for element in self.parser.elements
            if element["tag"] == "li"
            and "hero-method" in element["ancestor_classes"]
        ]
        self.assertEqual(len(method_steps), 3)
        self.assertTrue(method_steps[0].startswith("01 對焦"))
        self.assertTrue(method_steps[-1].startswith("03 優化"))

    def test_brand_image_is_loadable_and_portrait_oriented(self):
        self.assertTrue(HERO_IMAGE.is_file())
        with HERO_IMAGE.open("rb") as image_file:
            signature = image_file.read(24)
        self.assertEqual(signature[:8], b"\x89PNG\r\n\x1a\n")
        width, height = struct.unpack(">II", signature[16:24])
        self.assertGreaterEqual(width, 1000)
        self.assertGreater(height, width)

    def test_dashboard_portfolio_uses_cropped_png_artwork(self):
        dashboard_images = [
            element
            for element in self.parser.elements
            if element["tag"] == "img"
            and element["attrs"].get("alt") == "儀錶版視覺作品"
        ]
        self.assertEqual(len(dashboard_images), 1)
        self.assertEqual(
            dashboard_images[0]["attrs"].get("src"),
            "assets/images/儀錶版.png",
        )
        self.assertIn(
            "portfolio-item--dashboard",
            dashboard_images[0]["parent_classes"],
        )
        self.assertTrue(DASHBOARD_IMAGE.is_file())

        with DASHBOARD_IMAGE.open("rb") as image_file:
            signature = image_file.read(24)

        self.assertEqual(signature[:8], b"\x89PNG\r\n\x1a\n")
        width, height = struct.unpack(">II", signature[16:24])
        self.assertGreaterEqual(width, 1600)
        self.assertGreater(width / height, 1.6)
        self.assertLess(width / height, 1.8)

    def test_first_screen_offers_an_optimized_webp_image(self):
        webp_sources = [
            element
            for element in self.parser.elements
            if element["tag"] == "source"
            and "hero-media" in element["ancestor_classes"]
            and element["attrs"].get("type") == "image/webp"
        ]
        self.assertEqual(len(webp_sources), 1)
        self.assertEqual(
            webp_sources[0]["attrs"].get("srcset"),
            "assets/images/brand-v2/architectural-threshold.webp",
        )
        self.assertTrue(HERO_WEBP.is_file())
        self.assertLess(HERO_WEBP.stat().st_size, 900_000)

    def test_page_declares_a_loadable_brand_favicon(self):
        favicons = [
            element
            for element in self.parser.elements
            if element["tag"] == "link"
            and "icon" in element["attrs"].get("rel", "").split()
        ]
        self.assertEqual(len(favicons), 1)
        favicon_path = ROOT / favicons[0]["attrs"]["href"]
        self.assertTrue(favicon_path.is_file())

    def test_insights_and_portfolio_form_one_light_path(self):
        light_continuums = [
            element
            for element in self.parser.elements
            if "light-continuum" in element["attrs"].get("class", "").split()
        ]
        self.assertEqual(len(light_continuums), 1)

        connected_sections = [
            element["attrs"].get("id")
            for element in self.parser.elements
            if element["tag"] == "section"
            and "light-continuum" in element["ancestor_classes"]
        ]
        self.assertEqual(connected_sections, ["insights", "portfolio"])

        insight_nodes = [
            normalized(element["text"])
            for element in self.parser.elements
            if element["tag"] == "article"
            and "insight-node" in element["attrs"].get("class", "").split()
        ]
        self.assertEqual(len(insight_nodes), 3)
        self.assertTrue(insight_nodes[0].startswith("01 看見問題"))
        self.assertTrue(insight_nodes[-1].startswith("03 驗證成果"))

    def test_portfolio_items_support_keyboard_spotlighting(self):
        portfolio_items = [
            element
            for element in self.parser.elements
            if element["tag"] == "figure"
            and "portfolio-item" in element["attrs"].get("class", "").split()
        ]
        self.assertGreater(len(portfolio_items), 0)
        self.assertTrue(
            all(element["attrs"].get("tabindex") == "0" for element in portfolio_items)
        )

    def test_portfolio_heading_is_the_beam_target_without_a_detached_spot(self):
        beam_targets = [
            element
            for element in self.parser.elements
            if "portfolio-beam-target" in element["attrs"].get("class", "").split()
            and "portfolio" in element["ancestor_classes"]
        ]
        detached_spots = [
            element
            for element in self.parser.elements
            if "portfolio-light-hit" in element["attrs"].get("class", "").split()
        ]
        self.assertEqual(len(beam_targets), 1)
        beam_target_text = normalized(beam_targets[0]["text"])
        self.assertIn("Portfolio", beam_target_text)
        self.assertIn("作品集展示", beam_target_text)
        self.assertIn("以純畫面呈現近期作品與視覺成果。", beam_target_text)
        self.assertEqual(detached_spots, [])

    def test_contact_and_footer_are_the_final_blocks_after_portfolio(self):
        page_landmarks = [
            (element["tag"], element["attrs"].get("id"))
            for element in self.parser.elements
            if element["tag"] in {"section", "footer"}
        ]
        self.assertEqual(
            page_landmarks[-3:],
            [("section", "portfolio"), ("section", "contact"), ("footer", None)],
        )


if __name__ == "__main__":
    unittest.main()

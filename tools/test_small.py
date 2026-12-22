"""Verify the SMALL front panel against the packaged instrument catalog."""
import json
import unittest
from pathlib import Path

METADATA = Path(__file__).resolve().parents[1] / "package" / "metadata"


def read(name):
    return json.loads((METADATA / name).read_bytes())


class SmallPanelTests(unittest.TestCase):
    def setUp(self):
        self.panel = read("small.json")

    def test_dials_and_shortcuts_follow_the_instrument_parameter_order(self):
        parameters = read("parameters.json")["parameters"]
        expected = [p["id"] for p in sorted(parameters, key=lambda p: p["order"])]
        program, *dials = self.panel["home"]["components"]
        self.assertEqual(program, {"type": "program"})
        self.assertTrue(all(dial["type"] == "knob" for dial in dials))
        self.assertEqual([dial["parameter"] for dial in dials], expected)
        page, = self.panel["pages"]
        self.assertEqual({p["page"] for p in parameters}, {page["page"]})
        self.assertEqual([c["parameter"] for c in page["controls"]], expected)
        shortcuts = [item["parameter"] for item in self.panel["menu"]["items"]
                     if item["target"] == "page:" + page["page"]]
        self.assertEqual(shortcuts, expected)

    def test_factory_programs_have_distinct_illustrations(self):
        cards = self.panel["programs"]["items"]
        self.assertEqual([item["program"] for item in cards],
                         [preset["id"] for preset in read("presets.json")["presets"]])
        self.assertEqual(len({item["illustration"] for item in cards}), len(cards))

    def test_drawings_cover_all_three_optical_sizes(self):
        symbols = self.panel["symbols"]
        available = {"@" + symbol["id"] for symbol in symbols}
        required = {item["illustration"] for category in ("programs", "menu")
                    for item in self.panel[category]["items"] if "illustration" in item}
        for page in self.panel["pages"]:
            for control in page["controls"]:
                required.update(control["frames"])
        self.assertEqual(available, required)
        for symbol in symbols:
            for tier in ("small", "medium", "large"):
                self.assertTrue(symbol[tier].startswith("<svg "))


if __name__ == "__main__":
    unittest.main()

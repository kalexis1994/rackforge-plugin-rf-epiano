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
        home = self.panel["home"]
        self.assertEqual(home["layout"], "instrument")
        piano, tremolo, cabinet = home["sections"]
        self.assertEqual(piano["diagram"], "reed_piano")
        self.assertEqual([dial["parameter"] for dial in piano["controls"]], expected)
        for section, diagram, parameter in [(tremolo, "tremolo", "tremolo"),
                                            (cabinet, "crossfade", "speaker")]:
            self.assertEqual(section["diagram"], diagram)
            self.assertEqual([c["parameter"] for c in section["controls"]], [parameter])
        self.assertEqual(self.panel["pages"][0]["controls"][2]["frames"],
                         ["@jack", "@blend", "@cabinet"])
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

    def test_performance_stops_match_the_dials_and_include_factory_settings(self):
        expected = {
            "volume": ("green", [0.5, 0.7, 0.8, 0.9]),
            "tremolo": ("cyan", [0, 0.1, 0.25, 0.35, 0.5, 0.65, 0.8, 1]),
            "speaker": ("amber", [0, 0.33, 0.67, 1]),
        }
        parameters = {p["id"]: p["kind"] for p in read("parameters.json")["parameters"]}
        actions = self.panel["actions"]
        self.assertEqual(len({action["id"] for action in actions}), len(actions))
        self.assertEqual({a["parameter"] for a in actions}, set(parameters))
        for name, (color, stops) in expected.items():
            group = [a for a in actions if a["parameter"] == name]
            self.assertEqual({a["color"] for a in group}, {color})
            self.assertEqual(sorted(a["value"] for a in group if "off_value" not in a), stops)
            kind = parameters[name]
            self.assertIn(kind["default"], stops)
            self.assertTrue(all(kind["minimum"] <= v <= kind["maximum"] for v in stops))
        switches = {a["parameter"]: (a["off_value"], a["value"])
                    for a in actions if "off_value" in a}
        self.assertEqual(switches, {"tremolo": (0, 0.5), "speaker": (0, 1)})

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

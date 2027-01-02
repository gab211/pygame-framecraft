import json
import tempfile
import unittest
from pathlib import Path

import frameCraft as fc
from frameCraftPresentation import Presentation, SimulationAdapter


class JsonPresentationTests(unittest.TestCase):
    def load(self, data, simulations=None):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "presentation.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            return Presentation.from_json(path, simulations)

    def test_load_and_reenter_simulation(self):
        instances = []

        class Adapter(SimulationAdapter):
            def __init__(self):
                instances.append(self)

        deck = self.load({"schemaVersion": "1.0", "theme": {"accent": [1, 2, 3]},
                          "slides": [{"id": "a", "layout": "title"},
                                     {"id": "b", "layout": "simulation", "simulation": "ball"}]},
                         {"ball": Adapter})
        self.assertEqual(deck.theme.accent, (1, 2, 3))
        self.assertEqual(instances, [])
        deck._draw = lambda context, slide: None
        original_start = fc.START
        try:
            def run(scene):
                fc.FC_BOOT(scene)
                deck.next()
                fc.FC_STEP([], 0.1)
                deck.previous()
                fc.FC_STEP([], 0.1)
                deck.next()
                fc.FC_STEP([], 0.1)
                fc.FC_SHUTDOWN()
            fc.START = run
            deck.start()
        finally:
            fc.START = original_start
        self.assertEqual(len(instances), 2)
        self.assertIsNot(instances[0], instances[1])

    def test_faulty_slides_become_hints_and_empty_fields_are_ignored(self):
        # Fehlerhafte Einzelfolien werden an ihrer Position durch Hinweisfolien ersetzt; leere, doppelte und unbekannte Felder stören die übrigen Folien nicht.
        deck = self.load({"schemaVersion": "1.0", "slides": [
            {"id": "ok", "layout": "content", "text": "", "bullets": ["a"], "extra": 1},
            {"id": "both", "layout": "content", "text": "x", "bullets": ["b"]},
            {"id": "bad", "layout": "bad"},
            {"id": "sim", "layout": "simulation", "simulation": "missing"},
            {"id": "last", "layout": "title", "subtitle": ""}]})
        self.assertEqual([slide.id for slide in deck.slides], ["ok", "both", "bad", "sim", "last"])
        self.assertEqual(deck.slides[0].bullets, ["a"])
        self.assertEqual((deck.slides[1].text, deck.slides[1].bullets), ("", ["b"]))
        self.assertEqual([deck.slides[i].layout for i in (2, 3, 4)], ["content", "content", "title"])
        deck._validate()

    def test_invalid_json_reports_clear_error_and_keeps_file_unchanged(self):
        # Syntaktisch ungültiges JSON ergibt eine verständliche Fehlermeldung; die Quelldatei bleibt unverändert.
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "presentation.json"
            path.write_text("{ broken", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "presentation JSON is invalid"):
                Presentation.from_json(path)
            self.assertEqual(path.read_text(encoding="utf-8"), "{ broken")

    def test_invalid_data(self):
        slide = {"id": "x", "layout": "content"}
        cases = [
            ({"schemaVersion": "2.0", "slides": [slide]}, "schemaVersion"),
            ({"schemaVersion": "1.0", "slides": []}, "slides"),
            ({"schemaVersion": "1.0", "theme": {"accent": [0, True, 2]}, "slides": [slide]}, "theme.accent"),
        ]
        for data, message in cases:
            with self.subTest(data=data), self.assertRaisesRegex(ValueError, message):
                self.load(data)


if __name__ == "__main__":
    unittest.main()
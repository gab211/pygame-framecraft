import json

import pygame
import frameCraft as fc
from frameCraftPresentation import Presentation, Slide


def load_and_render(tmp_path, slide):
    path = tmp_path / "presentation.json"
    path.write_text(json.dumps({"schemaVersion": "1.0", "slides": [slide]}), encoding="utf-8")
    deck = Presentation.from_json(str(path))
    assert deck.slides[0].layout == slide["layout"]
    pygame.init()
    fc.GAME("test", window=(1280, 720))
    class Context:
        window = (1280, 720)
    deck._draw(Context(), deck.slides[0])
    assert not deck._warnings
    assert len(deck._text_names) > 2
    return deck


def test_table_json_render(tmp_path):
    deck = load_and_render(tmp_path, {"id": "table", "layout": "table", "title": "Tabelle",
                                     "text_above": "Einleitender Informationstext",
                                     "text_below": "Erklärung oder Interpretation",
                                     "table": {"headers": ["Name", "Wert"], "rows": [["Alpha", 12], ["Beta", 7]]}})
    assert deck.slides[0].table["rows"][0] == ["Alpha", 12]
    assert len(deck._layout_cache["table"][2]) >= 5
    calls = deck._layout_cache["table"][1]
    positions = {args[3]: args[2] for args, kwargs in calls}
    assert positions["Einleitender Informationstext"] < positions["Name"] < positions["Erklärung oder Interpretation"]
    assert Slide("t", "table", table=deck.slides[0].table, text_above="oben", text_below="unten").text_below == "unten"


def test_chart_json_render(tmp_path):
    deck = load_and_render(tmp_path, {"id": "chart", "layout": "chart", "title": "Diagramm",
                                     "text_above": "Einleitender Informationstext",
                                     "text_below": "Erklärung oder Interpretation",
                                     "chart": {"categories": ["A", "B", "C"], "values": [42, 58, 71], "x_label": "Gruppe", "y_label": "Wert"}})
    assert deck.slides[0].chart["values"] == [42, 58, 71]
    assert len(deck._layout_cache["chart"][2]) >= 6
    calls = deck._layout_cache["chart"][1]
    positions = {args[3]: args[2] for args, kwargs in calls}
    assert all(str(tick) in positions for tick in (0, 20, 40, 60, 80))
    assert positions["Einleitender Informationstext"] < positions["Wert"] < positions["Gruppe"] < positions["Erklärung oder Interpretation"]
    assert Slide("c", "chart", chart=deck.slides[0].chart, text_above="oben", text_below="unten").text_above == "oben"
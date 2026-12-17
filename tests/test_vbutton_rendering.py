"""Focused rendering checks for virtual-button icons and text fitting."""
import importlib
import sys
import types


def load_framecraft(monkeypatch):
    calls = []

    class Rect(object):
        def __init__(self, x, y, w, h):
            self.x, self.y, self.w, self.h = x, y, w, h

    class Surface(object):
        def blit(self, image, pos):
            calls.append(("blit", image.get_size(), pos))

    class Font(object):
        def __init__(self, default, size):
            self.size = size

        def render(self, text, antialias, color):
            return Rendered(text, self.size)

    class Rendered(object):
        def __init__(self, text, size):
            self.text, self.size = text, size

        def get_size(self):
            return (len(self.text) * self.size // 2, self.size)

    draw = types.SimpleNamespace()
    for name in ("rect", "line", "polygon", "arc"):
        setattr(draw, name, lambda *args, **kwargs: calls.append(("draw", args[0] if args else None)))
    fake_pygame = types.SimpleNamespace(Rect=Rect, draw=draw,
                                        font=types.SimpleNamespace(Font=Font))
    monkeypatch.setitem(sys.modules, "pygame", fake_pygame)
    monkeypatch.setitem(sys.modules, "frameCraftGFX", None)
    monkeypatch.setitem(sys.modules, "frameCraftUI", None)
    sys.modules.pop("frameCraft", None)
    module = importlib.import_module("frameCraft")
    module._CTX.vbuttons = []
    module._CTX.entities = {}
    return module, Surface(), calls


def test_vbutton_icon_uses_draw_primitives_without_text(monkeypatch):
    fc, screen, calls = load_framecraft(monkeypatch)
    fc.VBUTTON("play", "play", (10, 20, 40, 40), style={"icon": "play", "fg": (1, 2, 3)})
    fc.FC_DRAW(screen)
    assert any(call[0] == "draw" for call in calls)
    assert not any(call[0] == "blit" for call in calls)


def test_vbutton_text_shrinks_then_ellipsizes_inside_padding(monkeypatch):
    fc, screen, calls = load_framecraft(monkeypatch)
    fc.VBUTTON("label", "label", (0, 0, 50, 20), label="A very long label",
               style={"font": 24, "min_font": 10, "padding": 4})
    fc.FC_DRAW(screen)
    blits = [call for call in calls if call[0] == "blit"]
    assert len(blits) == 1
    _, (width, height), (x, y) = blits[0]
    assert width <= 42 and height <= 12
    assert x >= 4 and y >= 4
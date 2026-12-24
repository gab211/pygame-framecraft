"""Focused rendering checks for virtual-button icons and text fitting."""
import importlib
import sys
import types


def load_framecraft(monkeypatch, request):
    calls = []
    module_names = ("pygame", "frameCraftGFX", "frameCraftUI", "frameCraft")
    original_modules = {name: sys.modules.get(name) for name in module_names}
    originally_present = {name for name in module_names if name in sys.modules}

    def restore_modules():
        for name in module_names:
            if name in originally_present:
                sys.modules[name] = original_modules[name]
            else:
                sys.modules.pop(name, None)

    request.addfinalizer(restore_modules)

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
    sys.modules.pop("frameCraftUI", None)
    sys.modules.pop("frameCraft", None)
    module = importlib.import_module("frameCraft")
    module._CTX.vbuttons = []
    module._CTX.entities = {}
    return module, Surface(), calls


def test_vbutton_icon_uses_draw_primitives_without_text(monkeypatch, request):
    fc, screen, calls = load_framecraft(monkeypatch, request)
    fc.VBUTTON("play", "play", (10, 20, 40, 40), style={"icon": "play", "fg": (1, 2, 3)})
    fc.FC_DRAW(screen)
    assert any(call[0] == "draw" for call in calls)
    assert not any(call[0] == "blit" for call in calls)


def test_vbutton_text_shrinks_then_ellipsizes_inside_padding(monkeypatch, request):
    fc, screen, calls = load_framecraft(monkeypatch, request)
    fc.VBUTTON("label", "label", (0, 0, 50, 20), label="A very long label",
               style={"font": 24, "min_font": 10, "padding": 4})
    fc.FC_DRAW(screen)
    blits = [call for call in calls if call[0] == "blit"]
    assert len(blits) == 1
    _, (width, height), (x, y) = blits[0]
    assert width <= 42 and height <= 12
    assert x >= 4 and y >= 4


def test_vbutton_uses_layout_rect_and_does_not_duplicate_on_reset(monkeypatch, request):
    fc, screen, calls = load_framecraft(monkeypatch, request)
    import frameCraftUI as ui
    rect = ui.Anchor(ui.Layout(200, 80, padding=10).remaining(), 60, 30, "bottomright")
    button = fc.VBUTTON("go", "go", rect, label="Go")
    assert (button.rect.x, button.rect.y, button.rect.w, button.rect.h) == rect
    fc.VBUTTON("go", "go", rect, label="Go")
    assert len(fc._CTX.vbuttons) == 2  # legacy registration remains append-based
    fc._CTX.vbuttons = []
    fc.VBUTTON("go", "go", rect, label="Go")
    assert len(fc._CTX.vbuttons) == 1


def test_vbutton_visibility_and_enabled_state_are_independent(monkeypatch, request):
    fc, screen, calls = load_framecraft(monkeypatch, request)
    fc.BIND("go", "space")
    button = fc.VBUTTON("go-button", "go", (0, 0, 30, 30), visible=False)
    fc._CTX._keys_down.add("space")
    fc._fc_update_input([])
    assert fc._CTX.down("go")  # hidden does not disable keyboard action

    fc.VBUTTON_ENABLE("go-button", False)
    fc._fc_update_input([])
    assert not fc._CTX.down("go")
    assert not button.visible

    fc.VBUTTON_ENABLE("go-button", True)
    fc._fc_update_input([])
    assert fc._CTX.down("go")
    fc.VBUTTON_SHOW("go-button", True)
    assert button.visible and button.enabled


def test_vbutton_disabled_action_is_suppressed_until_enabled(monkeypatch, request):
    fc, screen, calls = load_framecraft(monkeypatch, request)
    fc.BIND("go", "space")
    button = fc.VBUTTON("go-button", "go", (0, 0, 30, 30))
    button.enabled = False
    fc._CTX._keys_down.add("space")
    fc._fc_update_input([])
    assert not fc._CTX.down("go")
    button.enabled = True
    fc._fc_update_input([])
    assert fc._CTX.down("go")
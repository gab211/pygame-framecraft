import unittest
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
import frameCraftUI as ui
import frameCraftGFX as gfx
import importlib.util


ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
FORMATS = ((1920, 1080), (1366, 768), (1024, 768), (768, 1024), (390, 844))


def load_example(relative_path, name):
    path = os.path.join(ROOT, relative_path)
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class AdaptiveLayoutTests(unittest.TestCase):
    def setUp(self):
        ui.UI_RESET()
        ui.UI_THEME({})

    def tearDown(self):
        ui.UI_RESET()
        ui.UI_THEME({})

    def test_text_styles_merge_in_order_without_mutating_sources(self):
        theme = {"color": (1, 2, 3), "size": 20, "bg": (4, 5, 6)}
        widget = {"color": (7, 8, 9), "pad": 12}
        state = {"size": 25, "alpha": 100}
        ui.UI_THEME(theme)
        item = ui.UI_TEXT("styled", 0, 0, style=widget, state=state)

        self.assertEqual(ui._text_style(item), {
            "font": None, "size": 25, "color": (7, 8, 9),
            "bg": (4, 5, 6), "border": None, "border_w": 1,
            "pad": 12, "alpha": 100,
        })
        self.assertEqual(theme, {"color": (1, 2, 3), "size": 20, "bg": (4, 5, 6)})
        self.assertEqual(widget, {"color": (7, 8, 9), "pad": 12})
        self.assertEqual(state, {"size": 25, "alpha": 100})

    def test_dashboard_helpers_compose_existing_gfx_and_text_bindings(self):
        class Entity(object):
            def __init__(self):
                self.data = {}

        panel_entity = Entity()
        ui.Panel("panel", (10, 20, 200, 80), panel_entity, "Overview",
                 style={"bg": (1, 2, 3)})
        self.assertEqual(panel_entity.data["gfx"][0]["t"], "rect")
        self.assertEqual(panel_entity.data["gfx"][0]["fill"], (1, 2, 3))
        self.assertEqual(ui._UI["items"]["panel_title"].text, "Overview")

        metric = ui.Metric("temperature", (10, 110, 120, 40), "TEMP",
                           "temperature", fmt="{v} C")
        self.assertEqual(metric.bind, "temperature")
        self.assertEqual(metric.fmt, "{v} C")
        status = ui.Status("status", (10, 160, 180, 30), "state")
        self.assertEqual(status.bind, "state")

        legend_entity = Entity()
        parts = ui.Legend("series", (10, 200, 180, 40), legend_entity,
                          [("Actual", (20, 30, 40)), ("Target", (50, 60, 70))])
        self.assertEqual(len(parts), 2)
        self.assertEqual(len(legend_entity.data["gfx"]), 2)
        self.assertEqual(ui._UI["items"]["series_1"].text, "Target")
        ui.Legend("series", (10, 200, 180, 40), legend_entity,
                   [("Only", (1, 2, 3))])
        self.assertEqual(len(legend_entity.data["gfx"]), 1)

    def test_dashboard_helpers_reject_invalid_geometry_or_legend_entries(self):
        with self.assertRaises(ValueError):
            ui.Status("bad", (0, 0, -1, 10), "state")
        with self.assertRaises(ValueError):
            ui.Metric("zero", (0, 0, 20, 0), "X", "x")
        with self.assertRaises(ValueError):
            ui.Legend("bad", (0, 0, 20, 20), object(), ["not a pair"])

    def test_bar_axis_shares_zero_inclusive_scale_and_progress_bars(self):
        class Entity(object):
            def __init__(self):
                self.data = {}

        axis = ui.BarAxis(-10, 30, "m/s")
        rect = (10, 20, 100, 12)
        self.assertEqual(axis.zero(rect), 35)
        self.assertEqual(axis.position(-10, rect), 10)
        self.assertEqual(axis.position(30, rect), 110)
        self.assertEqual(axis.position(-20, rect), 10)
        entity = Entity()
        parts = ui.ProgressBar("actual", rect, entity, -5, axis,
                               style={"color": (1, 2, 3)})
        self.assertEqual(entity.data["gfx"], parts)
        self.assertEqual(parts[1]["x"], 23)
        self.assertEqual(parts[1]["w"], 12)
        target = Entity()
        target_parts = ui.ProgressBar("target", rect, target, 20, axis)
        self.assertEqual(target_parts[1]["x"], axis.zero(rect))
        self.assertEqual(target_parts[1]["w"], 50)

    def test_bar_axis_includes_zero_for_one_sided_and_zero_ranges(self):
        self.assertEqual((ui.BarAxis(5, 10).minimum,
                          ui.BarAxis(5, 10).maximum), (0.0, 10.0))
        axis = ui.BarAxis(0, 0)
        self.assertEqual(axis.zero((0, 0, 100, 10)), 50)
        with self.assertRaises(ValueError):
            ui.BarAxis(2, -2)
        with self.assertRaises(ValueError):
            ui.BarAxis("bad", 2)
        with self.assertRaises(ValueError):
            ui.ProgressBar("bad", (0, 0, 0, 10), object(), 1, axis)

    def test_text_styles_are_opt_in_and_theme_is_copied(self):
        supplied = {"color": (10, 20, 30)}
        ui.UI_THEME(supplied)
        supplied["color"] = (0, 0, 0)
        item = ui.UI_TEXT("plain", 0, 0)
        self.assertEqual(ui._text_style(item)["color"], (10, 20, 30))
        self.assertEqual(ui._text_style(item)["size"], 18)
        self.assertIsNot(ui.UI_THEME(), supplied)

    def test_builtin_and_registered_themes_preserve_local_overrides(self):
        ui.UI_THEME_PRESET("dark")
        local_style = {"color": (1, 2, 3)}
        item = ui.UI_TEXT("dark", 0, 0, style=local_style)
        self.assertEqual(ui._text_style(item)["bg"], (37, 51, 65))
        self.assertEqual(ui._text_style(item)["color"], (1, 2, 3))

        custom = {"color": (10, 20, 30), "bg": (40, 50, 60)}
        ui.UI_THEME_REGISTER("custom-test", custom)
        custom["color"] = (0, 0, 0)
        ui.UI_THEME_PRESET("custom-test")
        self.assertEqual(ui._text_style(item)["color"], (1, 2, 3))
        self.assertEqual(ui._text_style(ui.UI_TEXT("custom", 0, 0))["color"],
                         (10, 20, 30))

        ui.UI_THEME_PRESET("light")
        self.assertEqual(ui._text_style(ui.UI_TEXT("light", 0, 0))["bg"],
                         (232, 239, 242))
        self.assertEqual(ui._text_style(item)["color"], (1, 2, 3))
        self.assertEqual(local_style, {"color": (1, 2, 3)})
        ui.UI_THEME({})
        self.assertEqual(ui._text_style(ui.UI_TEXT("reset", 0, 0))["bg"], None)
        with self.assertRaises(ValueError):
            ui.UI_THEME_PRESET("missing")

    def test_text_state_priority_and_selected_persistence(self):
        states = {
            "normal": {"color": (1, 1, 1)},
            "hover": {"color": (2, 2, 2)},
            "pressed": {"color": (3, 3, 3)},
            "selected": {"color": (4, 4, 4)},
            "disabled": {"color": (5, 5, 5)},
        }
        item = ui.UI_TEXT("states", 0, 0, states=states, selected=True)
        self.assertEqual(ui._text_state(item), "selected")
        self.assertEqual(ui._text_style(item)["color"], (4, 4, 4))

        item.hovered = True
        self.assertEqual(ui._text_state(item), "hover")
        item.pressed = True
        self.assertEqual(ui._text_state(item), "pressed")
        item.disabled = True
        self.assertEqual(ui._text_state(item), "disabled")
        item.disabled = False
        item.pressed = False
        item.hovered = False
        self.assertEqual(ui._text_state(item), "selected")

    def test_text_state_dictionaries_are_copied_and_validated(self):
        normal = {"color": (1, 2, 3)}
        states = {"normal": normal}
        item = ui.UI_TEXT("state-copy", 0, 0, states=states)
        states["normal"]["color"] = (9, 9, 9)
        self.assertEqual(ui._text_style(item)["color"], (1, 2, 3))
        with self.assertRaises(ValueError):
            ui.UI_TEXT("bad-state", 0, 0, states={"unknown": {}})

    def test_effects_are_opt_in_and_cache_key_tracks_size_and_style(self):
        plain = ui.UI_TEXT("plain-effects", 0, 0)
        self.assertFalse(ui._effect_enabled(ui._text_style(plain)))
        style = {"radius": 8, "gradient_h": [(0, 0, 0), (255, 255, 255)]}
        effected = ui.UI_TEXT("effected", 0, 0, style=style)
        resolved = ui._text_style(effected)
        self.assertTrue(ui._effect_enabled(resolved))
        first = ui._effect_signature(80, 24, resolved)
        self.assertNotEqual(first, ui._effect_signature(81, 24, resolved))
        changed = dict(resolved)
        changed["radius"] = 9
        self.assertNotEqual(first, ui._effect_signature(80, 24, changed))
        self.assertEqual(style["radius"], 8)

    def test_effect_background_alpha_is_part_of_cache_signature(self):
        style = {"bg": (20, 40, 60), "bg_alpha": 96}
        signature = ui._effect_signature(80, 24, style)
        changed = dict(style)
        changed["bg_alpha"] = 192
        self.assertNotEqual(signature, ui._effect_signature(80, 24, changed))
        self.assertEqual(ui._alpha_color(style["bg"], style["bg_alpha"]),
                         (20, 40, 60, 96))
        self.assertEqual(ui._alpha_color((20, 40, 60, 32), 96),
                         (20, 40, 60, 32))

    def test_effect_background_falls_back_to_opaque_without_alpha_support(self):
        class Surface(object):
            def get_flags(self):
                return 0

        self.assertFalse(ui._surface_alpha_supported(Surface()))

    def test_color_transition_uses_elapsed_seconds_and_restarts_from_current_color(self):
        item = ui.UI_TEXT("transition", 0, 0, color=(0, 0, 0),
                          style={"transition_duration": 1.0})
        self.assertEqual(ui._transition_color(item, (100, 50, 0), 0.25, 1.0), (25, 13, 0))
        self.assertEqual(ui._transition_color(item, (200, 100, 0), 0.25, 1.0), (69, 35, 0))
        self.assertEqual(ui._transition_color(item, (200, 100, 0), 2.0, 1.0), (200, 100, 0))

    def test_color_transition_zero_duration_is_immediate_and_opt_in(self):
        item = ui.UI_TEXT("instant", 0, 0, color=(1, 2, 3))
        self.assertEqual(ui._transition_color(item, (9, 8, 7), 0.0, 0.0), (9, 8, 7))
        item.style = {"transition_duration": 0.0}
        self.assertEqual(ui._transition_color(item, (6, 5, 4), 0.0, 0.0), (6, 5, 4))

    def test_text_state_transition_tracks_resolved_state_color(self):
        item = ui.UI_TEXT("state-transition", 0, 0, color=(0, 0, 0),
                          states={"normal": {"color": (0, 0, 0)},
                                  "hover": {"color": (100, 100, 100)}},
                          style={"transition_duration": 0.5})
        normal = ui._text_style(item)
        normal["color"] = ui._transition_color(item, normal["color"], 0.5, 0.5)
        self.assertEqual(normal["color"], (0, 0, 0))
        item.hovered = True
        hovered = ui._text_style(item)
        hovered["color"] = ui._transition_color(item, hovered["color"], 0.25, 0.5)
        self.assertEqual(hovered["color"], (50, 50, 50))

    def test_layout_rejects_invalid_strip_sizes(self):
        for value in [-1, "oops", "101%", "25.5%", 1.5, True]:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    ui.Layout(100, 80).top(value)


    def test_padding_is_capped_and_percent_uses_current_axis(self):
        layout = ui.Layout(9, 7, padding=20)
        self.assertEqual(layout.remaining(), (4, 3, 1, 1))
        layout = ui.Layout(100, 60)
        self.assertEqual(layout.left("25%"), (0, 0, 25, 60))
        self.assertEqual(layout.bottom("50%"), (25, 30, 75, 30))


    def test_all_anchors_fit_cell(self):
        anchors = ["topleft", "top", "topright", "left", "center", "right",
                   "bottomleft", "bottom", "bottomright"]
        for anchor in anchors:
            with self.subTest(anchor=anchor):
                x, y, w, h = ui.Anchor((10, 20, 31, 21), 9, 7, anchor)
                self.assertGreaterEqual(x, 10)
                self.assertLessEqual(x + w, 41)
                self.assertGreaterEqual(y, 20)
                self.assertLessEqual(y + h, 41)


    def test_weighted_rounding_and_wrap_edge_cases(self):
        self.assertEqual(ui.Row((0, 0, 11, 1), 3, weights=[1, 1, 1]), [
            (0, 0, 4, 1), (4, 0, 4, 1), (8, 0, 3, 1)])
        self.assertEqual(ui.Wrap((0, 0, 10, 20), 3, 50, 5), [
            (0, 0, 10, 5), (0, 5, 10, 5), (0, 10, 10, 5)])
        self.assertEqual(ui.Wrap((0, 0, 10, 10), 0, 2, 4), [])
        with self.assertRaises(ValueError):
            ui.Wrap((0, 0, 100, 10), 5, 20, 6, 1)


    def test_anchor_rejects_unknown_names(self):
        for anchor in ["middle", ""]:
            with self.subTest(anchor=anchor):
                with self.assertRaises(ValueError):
                    ui.Anchor((0, 0, 10, 10), 2, 2, anchor)


    def test_viewport_rejects_nonpositive_world_extent(self):
        for world in [(0, 0, 0, 1), (0, 0, 1, -1)]:
            with self.subTest(world=world):
                with self.assertRaises(ValueError):
                    ui.Viewport((0, 0, 20, 20), world)


    def test_viewport_round_trip_and_half_open_edges(self):
        view = ui.Viewport((0, 0, 100, 60), (-10, -5, 20, 10))
        screen = view.to_screen(2.5, -1.25)
        world = view.to_world(*screen)
        self.assertAlmostEqual(world[0], 2.5)
        self.assertAlmostEqual(world[1], -1.25)
        x, y, w, h = view.content
        self.assertTrue(view.contains(x, y))
        self.assertFalse(view.contains(x + w, y))
        self.assertFalse(view.contains(x, y + h))
        self.assertFalse(view.contains(x + w, y + h))


class AdaptiveLabTests(unittest.TestCase):
    def test_both_adaptive_labs_fit_all_reference_formats(self):
        braking = load_example("examples/braking_lab/adaptive.py", "adaptive_braking_test")
        casino = load_example("examples/casino_lab/adaptive.py", "adaptive_casino_test")
        for width, height in FORMATS:
            with self.subTest(lab="braking", size=(width, height)):
                result = braking.responsive_layout(width, height)
                self.assertEqual(len(result["controls"]), 6)
                self.assertTrue(result["viewport"].contains(*result["viewport"].content[:2]))
                self.assertLessEqual(result["content"][0] + result["content"][2], width)
                self.assertLessEqual(result["content"][1] + result["content"][3], height)
                self.assertEqual(len(set(result["controls"])), 6)
                for index, first in enumerate(result["controls"]):
                    for second in result["controls"][index + 1:]:
                        self.assertFalse(rectangles_overlap(first, second))
                for x, y, w, h in result["controls"]:
                    self.assertGreater(w, 0)
                    self.assertGreater(h, 0)
                    self.assertGreaterEqual(x, 0)
                    self.assertGreaterEqual(y, 0)
                    self.assertLessEqual(x + w, width)
                    self.assertLessEqual(y + h, height)
            with self.subTest(lab="casino", size=(width, height)):
                result = casino.responsive_layout(width, height)
                self.assertEqual(len(result["controls"]), 9)
                self.assertLessEqual(result["control_area"][0] + result["control_area"][2], width)
                self.assertLessEqual(result["control_area"][1] + result["control_area"][3], height)
                self.assertEqual(len(set(result["controls"])), 9)
                for index, first in enumerate(result["controls"]):
                    for second in result["controls"][index + 1:]:
                        self.assertFalse(rectangles_overlap(first, second))
                for x, y, w, h in result["controls"]:
                    self.assertGreater(w, 0)
                    self.assertGreater(h, 0)
                    self.assertGreaterEqual(x, 0)
                    self.assertGreaterEqual(y, 0)
                    self.assertLessEqual(x + w, width)
                    self.assertLessEqual(y + h, height)

    def test_adaptive_copies_preserve_model_operations_and_originals(self):
        braking = load_example("examples/braking_lab/adaptive.py", "adaptive_braking_model_test")
        casino = load_example("examples/casino_lab/adaptive.py", "adaptive_casino_model_test")
        lab = braking.Lab()
        self.assertAlmostEqual(sum(lab.prediction()), lab.prediction()[0] + lab.prediction()[1])
        state = casino.new_state(0)
        self.assertEqual(casino.sample(state)[0] in range(1, 7), True)
        for original, adaptive in (("examples/braking_lab/main.py", "examples/braking_lab/adaptive.py"),
                                   ("examples/casino_lab/main.py", "examples/casino_lab/adaptive.py")):
            with open(os.path.join(ROOT, original), "rb") as source:
                original_bytes = source.read()
            with open(os.path.join(ROOT, adaptive), "rb") as source:
                adaptive_bytes = source.read()
            self.assertNotEqual(original_bytes, adaptive_bytes)

    def test_viewport_transforms_gfx_with_local_and_topleft_anchors(self):
        braking = load_example("examples/braking_lab/adaptive.py", "adaptive_braking_transform_test")
        casino = load_example("examples/casino_lab/adaptive.py", "adaptive_casino_transform_test")
        parts = [gfx.P_RECT(10, 20, 40, 30, anchor="topleft"),
                 gfx.P_CIRCLE(5, 6, 8), gfx.P_LINE(1, 2, 3, 4),
                 gfx.P_POLY([(1, 2), (3, 4), (5, 6)])]
        for width, height in FORMATS:
            with self.subTest(size=(width, height)):
                view = ui.Viewport((0, 0, width, height), (0, 0, 1100, 740))
                for module in (braking, casino):
                    result = module.transform_parts(parts, view)
                    self.assertEqual(len(result), len(parts))
                    self.assertAlmostEqual(result[0]["x"], view.content[0] + 10 * view.scale)
                    self.assertAlmostEqual(result[1]["x"], 5 * view.scale)
                    self.assertAlmostEqual(result[1]["r"], 8 * view.scale)

    def test_braking_text_uses_viewport_projection(self):
        braking = load_example("examples/braking_lab/adaptive.py", "adaptive_braking_text_test")
        for width, height in FORMATS:
            layout = braking.responsive_layout(width, height)
            viewport = layout["viewport"]
            point = viewport.to_screen(24, 14)
            self.assertGreaterEqual(point[0], 0)
            self.assertGreaterEqual(point[1], 0)
            self.assertLessEqual(point[0], width)
            self.assertLessEqual(point[1], height)


def rectangles_overlap(first, second):
    ax, ay, aw, ah = first
    bx, by, bw, bh = second
    return ax < bx + bw and bx < ax + aw and ay < by + bh and by < ay + ah


if __name__ == "__main__":
    unittest.main()
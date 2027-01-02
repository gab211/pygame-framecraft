import unittest

import frameCraft as fc
from frameCraftPresentation import Presentation, Slide


class PresentationTests(unittest.TestCase):
    def test_layout_cache_measurements_and_invalidation(self):
        import pygame
        import frameCraftUI as ui
        pygame.init()
        fc.GAME("test", window=(1280, 720))
        ui.UI_RESET()
        slide = Slide("cache", "content", "Heading", bullets=["repeat word " * 20] * 60)
        deck = Presentation(slides=[slide])
        deck.current_slide = slide
        original = pygame.font.Font
        measurements = {}

        class FontProxy:
            def __init__(self, path, size):
                self.font = original(path, size)
                self.font_size = size

            def size(self, text):
                key = (self.font_size, text)
                measurements[key] = measurements.get(key, 0) + 1
                return self.font.size(text)

            def get_linesize(self):
                return self.font.get_linesize()

        try:
            pygame.font.Font = FontProxy
            deck._draw(fc._CTX, slide)
            self.assertTrue(measurements)
            self.assertEqual(max(measurements.values()), 1)
            before = dict(measurements)
            deck._event(pygame.event.Event(pygame.MOUSEWHEEL, y=-1))
            self.assertGreater(deck._scroll_offset, 0)
            deck._draw(fc._CTX, slide)
            self.assertEqual(measurements, before)
            slide.bullets[0] = "changed content"
            deck._draw(fc._CTX, slide)
            self.assertNotEqual(measurements, before)
            before = dict(measurements)
            deck.theme.body_size += 1
            deck._draw(fc._CTX, slide)
            self.assertNotEqual(measurements, before)
            before = dict(measurements)
            fc._CTX.window = (800, 600)
            deck._layout(fc._CTX, slide)
            self.assertNotEqual(measurements, before)
        finally:
            pygame.font.Font = original

    def deck(self):
        return Presentation(slides=[Slide("one", "title", "One"),
                                    Slide("two", "content", "Two")])

    def test_validation_rejects_empty_and_duplicate_ids(self):
        with self.assertRaises(ValueError):
            Presentation()._validate()
        deck = Presentation(slides=[Slide("same", "title"), Slide("same", "title")])
        with self.assertRaisesRegex(ValueError, "duplicate"):
            deck._validate()

    def test_navigation_is_bounded_and_queued(self):
        deck = self.deck()
        self.assertIsNone(deck.index)
        self.assertFalse(deck.previous())
        deck.index = 0
        self.assertTrue(deck.next())
        self.assertEqual(deck._pending, 1)
        self.assertFalse(deck.next())
        self.assertTrue(deck.previous())
        self.assertIsNone(deck._pending)
        with self.assertRaises(ValueError):
            deck.goto("missing")

    def test_key_repeat_does_not_skip_slides(self):
        import pygame
        deck = Presentation(slides=[Slide("a", "title"), Slide("b", "title"),
                                    Slide("c", "title")])
        deck.index = 0
        down = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_PAGEDOWN)
        up = pygame.event.Event(pygame.KEYUP, key=pygame.K_PAGEDOWN)
        deck._event(down)
        deck._event(down)
        self.assertEqual(deck._pending, 1)
        deck._event(up)
        deck._event(down)
        self.assertEqual(deck._pending, 2)

    def test_unsupported_features_are_rejected(self):
        for slide in (Slide("image", "title", image="photo.png"),
                      Slide("chart", "chart"),
                      Slide("mixed", "content", text="x", bullets=["y"])):
            with self.subTest(slide=slide.id), self.assertRaises(ValueError):
                Presentation(slides=[slide])._validate()

    def test_render_scaling_wrap_overflow_and_resize(self):
        import contextlib
        import io
        import pygame
        import frameCraftUI as ui
        pygame.init()
        slide = Slide("wide", "two_columns", title="A long title " * 8,
                      bullets=["A wrapped bullet with several words " * 5],
                      right_text="Right column content")
        deck = Presentation(slides=[slide])
        deck._validate()
        fc.GAME("test", window=(1280, 720))
        ui.UI_RESET()
        deck._draw(fc._CTX, slide)
        self.assertGreater(len(deck._text_names), 4)
        for size in ((1280, 720), (1024, 768), (800, 600)):
            surface = pygame.Surface(size)
            fc.FC_DRAW(surface)
            fc.FC_DRAW(surface)  # resized background is applied on the next render pass
            self.assertEqual(deck._layout_size, size)
            if size[1] * 16 != size[0] * 9:
                self.assertEqual(tuple(surface.get_at((0, 0)))[:3], (0, 0, 0))
                self.assertEqual(tuple(surface.get_at((size[0] // 2, size[1] // 2)))[:3], deck.theme.background)
        overflow = Slide("overflow", "content", title="title", text="word " * 5000)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            ui.UI_RESET()
            deck._draw(fc._CTX, overflow)
        self.assertNotIn("slide overflow, field text", out.getvalue())
        self.assertGreater(deck._scroll_max, 0)

    def test_two_columns_validation(self):
        Presentation(slides=[Slide("ok", "two_columns", text="left", right_bullets=["right"])])._validate()
        with self.assertRaisesRegex(ValueError, "right_text"):
            Presentation(slides=[Slide("bad", "two_columns", right_text="x", right_bullets=["y"])])._validate()

    def test_adaptive_sizes_and_theme_scaling(self):
        import pygame
        import frameCraftUI as ui
        from frameCraftPresentation import PresentationTheme
        pygame.init()
        fc.GAME("test", window=(1280, 720))
        def render(slide, theme=None):
            ui.UI_RESET()
            deck = Presentation(slides=[slide], theme=theme)
            deck._draw(fc._CTX, slide)
            return {ui._UI["items"][name].text: ui._UI["items"][name].style["size"]
                    for name in deck._text_names}
        short = render(Slide("short", "title", "Heading", subtitle="Subheading"))
        self.assertEqual((short["Heading"], short["Subheading"]), (88, 42))
        scaled = render(Slide("scaled", "title", "Heading", subtitle="Subheading"),
                        PresentationTheme(title_size=28, body_size=15))
        self.assertEqual((scaled["Heading"], scaled["Subheading"]), (44, 21))
        dense = render(Slide("dense", "content", "Heading", bullets=["word " * 20] * 8))
        self.assertLess(min(size for text, size in dense.items() if "word" in text), 42)

    def test_adaptive_two_columns_share_size(self):
        import pygame
        import frameCraftUI as ui
        pygame.init()
        fc.GAME("test", window=(1280, 720))
        def render(right):
            ui.UI_RESET()
            slide = Slide("columns", "two_columns", "Heading", text="LeftMarker",
                          right_bullets=[right])
            deck = Presentation(slides=[slide])
            deck._draw(fc._CTX, slide)
            items = [ui._UI["items"][name] for name in deck._text_names]
            return next(item.style["size"] for item in items if item.text == "LeftMarker"), items
        large, _ = render("RightMarker")
        small, items = render("RightMarker " * 100)
        self.assertLess(small, large)
        self.assertTrue(all(item.style["size"] == small for item in items
                            if "RightMarker" in item.text))

    def test_scroll_reaches_all_lines_and_clamps(self):
        import pygame
        import frameCraftUI as ui
        pygame.init()
        fc.GAME("test", window=(1280, 720))
        ui.UI_RESET()
        values = ["Line%03d" % i for i in range(90)]
        slide = Slide("scroll", "two_columns", "Heading", bullets=values,
                      right_text="\n".join("Right%03d" % i for i in range(90)))
        deck = Presentation(slides=[slide])
        deck.current_slide = slide
        deck._draw(fc._CTX, slide)
        seen = set()
        while True:
            seen.update(ui._UI["items"][name].text for name in deck._text_names)
            old = deck._scroll_offset
            deck._event(pygame.event.Event(pygame.MOUSEWHEEL, y=-1))
            if old == deck._scroll_offset:
                break
        self.assertTrue(set(values).issubset(seen))
        self.assertTrue(set("Right%03d" % i for i in range(90)).issubset(seen))
        self.assertEqual(deck._scroll_offset, deck._scroll_max)
        deck._event(pygame.event.Event(pygame.MOUSEWHEEL, y=100000))
        self.assertEqual(deck._scroll_offset, 0)
        deck._event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_DOWN))
        self.assertGreater(deck._scroll_offset, 0)
        deck._event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_UP))
        self.assertEqual(deck._scroll_offset, 0)
        fc._CTX.window = (800, 600)
        deck._layout(fc._CTX, slide)
        self.assertLessEqual(deck._scroll_offset, deck._scroll_max)

    def test_scroll_reset_and_simulation_navigation(self):
        import pygame
        from frameCraftPresentation import SimulationAdapter
        pygame.init()
        slides = [Slide("content", "content", "Heading", text="word " * 1000),
                  Slide("sim", "simulation", simulation=SimulationAdapter)]
        deck = Presentation(slides=slides)
        original_start = fc.START
        try:
            def run(scene):
                fc.FC_BOOT(scene)
                deck._event(pygame.event.Event(pygame.MOUSEWHEEL, y=-5))
                self.assertGreater(deck._scroll_offset, 0)
                deck._event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_PAGEDOWN))
                fc.FC_STEP([], 0.1)
                self.assertEqual(deck.current_id, "sim")
                self.assertEqual(deck._scroll_offset, 0)
                deck._event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_DOWN))
                deck._event(pygame.event.Event(pygame.MOUSEWHEEL, y=-5))
                self.assertEqual(deck._scroll_offset, 0)
                deck._event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_PAGEUP))
                fc.FC_STEP([], 0.1)
                self.assertEqual(deck.current_id, "content")
                self.assertEqual(deck._scroll_offset, 0)
            fc.START = run
            deck.start()
        finally:
            fc.START = original_start

    def test_shutdown_callbacks_continue_and_run_once(self):
        calls = []
        fc._FC_SHUTDOWN_DONE = False
        fc._FC_SHUTDOWN_CALLBACKS[:] = []
        fc.ON_SHUTDOWN(lambda: (_ for _ in ()).throw(RuntimeError("expected")))
        fc.ON_SHUTDOWN(lambda: calls.append("done"))
        fc.FC_SHUTDOWN()
        fc.FC_SHUTDOWN()
        self.assertEqual(calls, ["done"])

    def test_start_registers_scenes_and_applies_navigation_at_update_hook(self):
        import frameCraftPresentation as presentation_module
        deck = self.deck()
        original_start = fc.START
        original_pygame = presentation_module.pygame
        try:
            def simulated_start(scene):
                fc.FC_BOOT(scene)
                self.assertEqual(deck.index, 0)
                self.assertTrue(deck.next())
                fc.FC_STEP([], 0.1)
                self.assertEqual(deck.current_id, "two")
                self.assertAlmostEqual(deck.elapsed, 0.1)
                self.assertTrue(deck.previous())
                fc.FC_STEP([], 0.2)
                self.assertEqual(deck.current_id, "one")
                self.assertAlmostEqual(deck.elapsed, 0.3)
            fc.START = simulated_start
            presentation_module.pygame = None
            deck._draw = lambda ctx, slide: None
            fc._FC_SHUTDOWN_DONE = False
            fc._FC_UPDATE_HOOKS[:] = []
            deck.start()
            self.assertEqual(deck.index, 0)
            self.assertFalse(deck.is_running)
        finally:
            fc.START = original_start
            presentation_module.pygame = original_pygame
            fc._FC_UPDATE_HOOKS[:] = []
            fc._FC_SHUTDOWN_CALLBACKS[:] = []
            fc._FC_SHUTDOWN_DONE = False
            fc._CTX.running = False


if __name__ == "__main__":
    unittest.main()
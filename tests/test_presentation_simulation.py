import unittest

import frameCraft as fc
from frameCraftPresentation import Presentation, SimulationAdapter, Slide


class SimulationPresentationTests(unittest.TestCase):
    def test_lifecycle_reentry_and_shutdown(self):
        calls = []
        instances = []

        class Adapter(SimulationAdapter):
            def __init__(self):
                instances.append(self)

            def enter(self, context):
                calls.append((self, "enter"))

            def pause(self): calls.append((self, "pause"))
            def resume(self): calls.append((self, "resume"))
            def reset(self): calls.append((self, "reset"))
            def leave(self): calls.append((self, "leave"))

        deck = Presentation(slides=[Slide("intro", "title"),
                                    Slide("sim", "simulation", simulation=Adapter),
                                    Slide("end", "title")])
        deck._draw = lambda context, slide: None
        original_start = fc.START
        try:
            def run(scene):
                fc.FC_BOOT(scene)
                deck.pause_simulation()
                deck.next()
                fc.FC_STEP([], 0.1)
                deck.pause_simulation()
                deck.resume_simulation()
                deck.reset_simulation()
                self.assertFalse(fc.IS_PAUSED())
                deck.next()
                fc.FC_STEP([], 0.1)
                deck.previous()
                fc.FC_STEP([], 0.1)
                fc.FC_SHUTDOWN()
                fc.FC_SHUTDOWN()
            fc.START = run
            deck.start()
        finally:
            fc.START = original_start
        self.assertEqual(len(instances), 2)
        self.assertEqual([name for obj, name in calls if obj is instances[0]],
                         ["enter", "pause", "resume", "reset", "leave"])
        self.assertEqual([name for obj, name in calls if obj is instances[1]],
                         ["enter", "leave"])

    def test_enter_and_leave_failures_clean_up(self):
        calls = []

        class Broken(SimulationAdapter):
            def enter(self, context):
                raise ValueError("bad enter")

            def leave(self):
                calls.append("leave")
                raise ValueError("bad leave")

        deck = Presentation(slides=[Slide("sim", "simulation", simulation=Broken)])
        deck._draw = lambda context, slide: None
        original_start = fc.START
        try:
            fc.START = lambda scene: fc.FC_BOOT(scene)
            with self.assertRaisesRegex(RuntimeError, "bad enter.*bad leave"):
                deck.start()
            self.assertEqual(calls, ["leave"])
            self.assertIsNone(deck._adapter)
            self.assertIsNotNone(deck.simulation_error)
            self.assertFalse(deck.is_running)
        finally:
            fc.START = original_start

    def test_factory_validation(self):
        for slide in (Slide("missing", "simulation"),
                      Slide("wrong", "content", simulation=SimulationAdapter)):
            with self.assertRaises(ValueError):
                Presentation(slides=[slide])._validate()


if __name__ == "__main__":
    unittest.main()
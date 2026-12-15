"""Interactive gallery for frameCraftGFX's built-in particle effects."""
import pygame
import frameCraft as fc
import frameCraftGFX as gfx
import frameCraftUI as ui

W, H = 900, 620
NAMES = ("explosion", "fire", "smoke", "sparks", "electric", "dust", "debris", "shockwave", "confetti")
CYAN, MUTED, WHITE = (65, 220, 220), (145, 163, 187), (235, 241, 250)


def main():
    fc.GAME("frameCraft | Effects Showcase", window=(W, H), fps=60, background=(12, 18, 31))
    fc.SCENE("effects_showcase")

    @fc.SCENE_BUILD("effects_showcase")
    def build(ctx):
        gfx.reset_effects()
        gfx.register_effect("aurora", {"count": 30, "speed": 55, "life": 1.4, "size": 3,
                          "grow": 2, "gravity": -8, "drag": .3, "spread": 1,
                          "colors": [(65, 220, 220), (137, 108, 255), (255, 117, 180)]})
        ctx.vars.update(selected=0, intensity=1.0, size=1.0, duration=1.0,
                        emitter=None, emitter_x=625.0, emitter_y=400.0)
        for key, keys in (("previous", ["left", "a"]), ("next", ["right", "d"]),
                          ("fire", ["return"]), ("more", ["up"]), ("less", ["down"]),
                          ("larger", ["+"]), ("smaller", ["-"]),
                          ("longer", ["]"]), ("shorter", ["["]),
                          ("stream", ["e"]), ("reset", ["r"])):
            fc.BIND(key, keys)
        for i in range(9):
            fc.BIND("select_" + str(i), [str(i + 1)])
            fc.VBUTTON("effect_button_" + str(i), "select_" + str(i),
                       (28 + (i % 3) * 190, 132 + (i // 3) * 48, 176, 38),
                       "%d  %s" % (i + 1, NAMES[i].title()))
        fc.BIND("select_custom", ["0"])
        fc.VBUTTON("effect_custom", "select_custom", (28, 276, 176, 38), "0  Aurora (custom)")

        def update(frame):
            v = frame.vars
            if frame.pressed("previous"): v["selected"] = (v["selected"] - 1) % 10
            if frame.pressed("next"): v["selected"] = (v["selected"] + 1) % 10
            for i in range(9):
                if frame.pressed("select_" + str(i)): v["selected"] = i
            if frame.pressed("select_custom"): v["selected"] = 9
            if frame.pressed("more"): v["intensity"] = min(3, v["intensity"] + .25)
            if frame.pressed("less"): v["intensity"] = max(.25, v["intensity"] - .25)
            if frame.pressed("larger"): v["size"] = min(3, v["size"] + .25)
            if frame.pressed("smaller"): v["size"] = max(.25, v["size"] - .25)
            if frame.pressed("longer"): v["duration"] = min(3, v["duration"] + .25)
            if frame.pressed("shorter"): v["duration"] = max(.25, v["duration"] - .25)
            if frame.pressed("fire"):
                profile = "aurora" if v["selected"] == 9 else NAMES[v["selected"]]
                gfx.effect(profile, (v["emitter_x"], v["emitter_y"]), intensity=v["intensity"], size=v["size"], duration=v["duration"])
            if frame.pressed("stream"):
                if v["emitter"] is None:
                    v["emitter"] = gfx.emitter("sparks", (v["emitter_x"], v["emitter_y"]), rate=18, intensity=.45, size=.65, duration=.7)
                else:
                    v["emitter"].stop(); v["emitter"] = None
            keys = pygame.key.get_pressed()
            v["emitter_x"] = max(220, min(W - 40, v["emitter_x"] + (keys[pygame.K_RIGHT] - keys[pygame.K_LEFT]) * 180 * frame.dt))
            v["emitter_y"] = max(330, min(H - 70, v["emitter_y"] + (keys[pygame.K_DOWN] - keys[pygame.K_UP]) * 180 * frame.dt))
            if v["emitter"] is not None: v["emitter"].set_position((v["emitter_x"], v["emitter_y"]))
            if frame.pressed("reset"):
                gfx.reset_effects(); v["emitter"] = None

        def overlay(frame):
            v = frame.vars
            ui.UI_TEXT("effects_title", 28, 20, "EFFECTS SHOWCASE", size=28, color=CYAN)
            ui.UI_TEXT("effects_hint", 28, 64, "Select 1–9 / 0  ·  ENTER burst  ·  E emitter  ·  Arrows move emitter", size=16, color=MUTED)
            title = "Aurora (custom)" if v["selected"] == 9 else NAMES[v["selected"]].title()
            ui.UI_TEXT("effects_selected", 610, 132, "PREVIEW / " + title, size=22, color=WHITE)
            ui.UI_TEXT("effects_values", 610, 170, "Intensity %.2f   Size %.2f   Duration %.2fs" % (v["intensity"], v["size"], v["duration"]), size=16, color=CYAN)
            ui.UI_TEXT("effects_adjust", 610, 210, "↑/↓ intensity   +/- size   [/] duration", size=15, color=MUTED)
            ui.UI_TEXT("effects_stream", 610, 245, "Emitter: " + ("RUNNING" if v["emitter"] else "STOPPED"), size=16, color=WHITE)
        # Core advances/draws GFX effects through its managed lifecycle; no second loop.
        fc.RULE(update)
        fc.RULE(overlay)

    fc.START_STANDALONE("effects_showcase")


if __name__ == "__main__":
    main()
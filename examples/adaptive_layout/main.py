"""Small layout/theme demo; edit dimensions and THEME to switch variants."""
import frameCraft as fc
import frameCraftGFX as gfx
import frameCraftUI as ui

WIDTH = 960
HEIGHT = 600
THEME = "dark"  # "light" is the alternate built-in theme.
BG = (20, 28, 38)
PANEL = (37, 51, 65)
ACCENT = (72, 190, 210)
WHITE = (235, 242, 245)
MUTED = (150, 170, 182)


@fc.SCENE_BUILD("adaptive_layout")
def build(ctx):
    # Scene construction is the theme boundary; avoid carrying styles across scenes.
    ui.UI_RESET()
    ui.UI_THEME_PRESET(THEME)
    layout = ui.Layout(WIDTH, HEIGHT, padding=8)
    header = layout.top(28)
    controls = layout.bottom(32)
    portrait = layout.is_portrait()
    cards = ui.Grid(layout.top(80 if portrait else 40),
                    2 if portrait else 4, 2 if portrait else 1, gap=4)
    view = ui.Viewport(ui.Inset(layout.remaining(), 4), (-10, -5, 20, 10))

    canvas = fc.ENTITY("adaptive_canvas", (0, 0))
    parts = []

    def rect(box, color, outline=None, z=0):
        parts.append(gfx.P_RECT(box[0], box[1], box[2], box[3], fill=color,
                                outline=outline, width=1, anchor="topleft", z=z))

    theme = ui.UI_THEME()
    panel = theme.get("bg", PANEL)
    text_color = theme.get("color", WHITE)
    accent = theme.get("border", ACCENT)
    rect(header, panel)
    ui.UI_TEXT("title", header[0] + 8, header[1] + 4,
               "Adaptive layout  /  %s" % ("portrait" if portrait else "landscape"),
               size=16, color=text_color)
    values = [("TEMP", "21.4 C"), ("PRESS", "101 kPa"),
              ("SPEED", "3.2 m/s"), ("LEVEL", "68 pct")]
    for i, box in enumerate(cards):
        rect(box, panel)
        ui.UI_TEXT("metric_%d" % i, box[0] + 6, box[1] + 5,
                   values[i][0] + "  " + values[i][1], size=14, color=accent)

    rect(view.content, (27, 40, 50), accent, 1)
    center = view.to_screen(0, 0)
    parts.append(gfx.P_CIRCLE(center[0], center[1], 6, fill=accent, z=2))
    ui.UI_TEXT("world", view.content[0] + 8, view.content[1] + 6,
               "World (0, 0)  ->  (%.0f, %.0f) px" % center,
               size=14, color=text_color)
    rect(controls, panel)
    ui.UI_TEXT("controls", controls[0] + 8, controls[1] + 7,
               "Layout demo  |  no controls registered", size=14, color=text_color)
    gfx.set_gfx(canvas, parts)
    # Do not leak this scene's theme to subsequent scene construction.
    ui.UI_THEME({})


fc.GAME("Adaptive layout", window=(WIDTH, HEIGHT), fps=60, background=BG)
fc.SCENE("adaptive_layout")
fc.START_STANDALONE("adaptive_layout")
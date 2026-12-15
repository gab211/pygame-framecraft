# Getting started

Install with `python -m pip install pygame-framecraft`, or install a checkout using `python -m pip install -e .`. Core rendering requires Pygame. See [integration notes](integration/coderoom.md) for host-managed execution.

```python
import frameCraft as fc
import frameCraftGFX as gfx
import frameCraftUI as ui

fc.GAME("First game", window=(640, 400), fps=60)
fc.SCENE("main")

@fc.SCENE_BUILD("main")
def build(ctx):
    player = fc.ENTITY("player", (320, 200), tag="player")
    fc.RECT(player.name, 32, 32)
    gfx.set_gfx(player, [gfx.P_CIRCLE(0, 0, 12, fill=(70, 180, 255))])
    ui.UI_TEXT("hint", 8, 8, "Arrow keys move")

    fc.BIND("left", "left")
    fc.BIND("right", "right")

    @fc.RULE
    def update(ctx):
        player.x += (ctx.down("right") - ctx.down("left")) * 180 * ctx.dt

fc.START()
```

For host-controlled mode use `FC_BOOT(scene)`, then call `FC_STEP(events, dt)` and `FC_DRAW(screen)` from the host loop. Consult the [Core API](api/core.md) for actual callback semantics and [architecture](architecture.md) for lifecycle details.
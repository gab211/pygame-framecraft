# Getting started

Install with `python -m pip install pygame-framecraft`, or install a checkout using `python -m pip install -e .`. Core rendering requires Pygame. See [integration notes](integration/coderoom.md) for host-managed execution. For a first game, Core is sufficient; add GFX for procedural entity art and UI for responsive layout, text and charts. Physics and headless Sim can be used without Pygame.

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

For host-controlled mode use `FC_BOOT(scene)`, then call `FC_STEP(events, dt)` and `FC_DRAW(screen)` from the host loop. Do not call `START()` in a hosted program. Consult [Core API](api/core.md) for callback semantics, [GFX API](api/gfx.md) and [UI API](api/ui.md) for presentation, [architecture](architecture.md) for lifecycle, and the [AI Engine Contract](ai/engine-contract.md) plus [generation guidelines](ai/generation-guidelines.md) when generating code. The scene builder is rerun on reset; create scene-owned entities and registrations inside it.
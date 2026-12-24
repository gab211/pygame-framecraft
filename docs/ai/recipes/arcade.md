# Arcade Game

## Purpose
Build a small real-time arcade game with keyboard input, moving entities, collisions, and a score.

## Recommended architecture
Use Core for scene lifecycle, actions, frame rules, and overlap callbacks; add GFX for procedural visuals and UI for a HUD. Keep game state in `ctx.vars`, and register entities and callbacks once in the scene builder.

## Required modules and APIs
`frameCraft` (`GAME`, `SCENE`, `SCENE_BUILD`, `ENTITY`, `RECT`, `BIND`, `RULE`, `ON_COLLIDE`, `START`); `frameCraftGFX` (`P_CIRCLE`, `set_gfx`); `frameCraftUI` (`UI_TEXT`).

## Minimal working code skeleton
```python
import frameCraft as fc
import frameCraftGFX as gfx
import frameCraftUI as ui

fc.GAME("Arcade", window=(640, 480), background=(18, 22, 38))
fc.SCENE("main", score=0)

@fc.SCENE_BUILD("main")
def build(ctx):
    fc.BIND("left", ["left", "a"])
    fc.BIND("right", ["right", "d"])
    player = fc.ENTITY("player", pos=(320, 420), tag="player")
    fc.RECT("player", 28, 28)
    gfx.set_gfx(player, [gfx.P_CIRCLE(0, 0, 14, fill=(70, 190, 245))])
    target = fc.ENTITY("target", pos=(320, 120), tag="target")
    fc.RECT("target", 32, 32)
    gfx.set_gfx(target, [gfx.P_CIRCLE(0, 0, 16, fill=(245, 100, 75))])
    ui.UI_TEXT("score", 12, 12, bind=lambda c: "Score: " + str(c.vars["score"]))

    def update(c):
        p = c.E("player")
        p.x += (int(c.down("right")) - int(c.down("left"))) * 220 * c.dt
        p.x = max(14, min(c.window[0] - 14, p.x))
    fc.RULE(update)

    def hit(c, a, b):
        c.vars["score"] += 1
        b.x = 40 + (c.vars["score"] * 83) % (c.window[0] - 80)
        b.y = 60 + (c.vars["score"] * 47) % 260
    fc.ON_COLLIDE("player", "target", hit)

fc.START()
```

## Common mistakes
- Assuming `solid=True` resolves collisions; Core overlap callbacks do not separate bodies.
- Registering UI, entities, or rules inside a per-frame callback.
- Using `pressed` for continuous movement; use `down` for held input.
- Assuming audio, images, or host-specific services are available.
# Platformer

## Purpose
Create a side-view platform game using a tilemap, tile collision, and the built-in player controller.

## Recommended architecture
Use Core for the map and platform movement, GFX for procedural character art, and UI only for status text. Keep map symbols and collision definitions explicit; build the map once per scene.

## Required modules and APIs
`frameCraft` (`GAME`, `SCENE`, `SCENE_BUILD`, `TILEMAP`, `TILE_DEFINE`, `TILESET`, `TILE_COLLISION`, `ENTITY`, `RECT`, `PLATFORMER`, `BIND`, `RULE`, `START`); `frameCraftGFX` (`character`, `set_gfx`); `frameCraftUI` (`UI_TEXT`).

## Minimal working code skeleton
```python
import frameCraft as fc
import frameCraftGFX as gfx
import frameCraftUI as ui

fc.GAME("Platformer", window=(640, 480), tile=32, background=(25, 35, 55))
fc.SCENE("main")

@fc.SCENE_BUILD("main")
def build(ctx):
    rows = ["...................."] * 13 + ["####################"] * 2
    fc.TILEMAP("level", rows)
    fc.TILE_DEFINE("level", "#", solid=True, kind="platform")
    fc.TILE_DEFINE("level", ".", kind="empty")
    fc.TILESET("level", style="nature")
    fc.TILE_COLLISION("player", "level")
    player = fc.ENTITY("player", pos=(96, 352), tag="player")
    fc.RECT("player", 24, 30)
    gfx.set_gfx(player, gfx.character(size=32))
    fc.BIND("left", ["left", "a"])
    fc.BIND("right", ["right", "d"])
    fc.BIND("jump", ["space", "up", "w"])
    fc.PLATFORMER("player", "level", speed=190, gravity=850, jump=380)
    ui.UI_TEXT("help", 12, 12, "Move: A/D or arrows   Jump: Space")

    def update(c):
        if c.pressed("jump") and fc.GROUNDED("player"):
            fc.JUMP("player")
    fc.RULE(update)

fc.START()
```

## Common mistakes
- Treating Core `solid` or AABB overlap as platform physics; use `TILE_COLLISION` and `PLATFORMER`.
- Forgetting screen y increases downward; platformer gravity is positive.
- Calling `JUMP` continuously from a held action; gate it with `pressed`.
- Recreating the tilemap or registering controls each frame.
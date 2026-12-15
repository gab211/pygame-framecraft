# Game development

Configure the game, declare scenes, and build entities in `SCENE_BUILD`. Bind keys to semantic actions, then implement movement in `RULE`; keep rendering declarative with GFX and overlay status with UI.

```python
fc.GAME("Runner", window=(800, 450))
fc.SCENE("play")
@fc.SCENE_BUILD("play")
def build(ctx):
    player = fc.ENTITY("player", (80, 200), tag="player")
    fc.RECT("player", 28, 28)
    fc.BIND("jump", "space")
    ui.UI_TEXT("score", 8, 8, bind="score", fmt="Score: {v}")
    ctx.vars["score"] = 0
    @fc.RULE
    def update(ctx):
        if ctx.pressed("jump"):
            player.vy = -240
        player.y += player.vy * ctx.dt
```

Add GFX descriptions with `gfx.set_gfx`; for runtime setup and collision distinctions see [Core API](../api/core.md).
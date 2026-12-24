# Visualization

## Purpose
Show a changing mathematical signal as procedural geometry and a readable chart without external assets.

## Recommended architecture
Keep the equation and sample state in a Core rule, then send the same computed values to GFX geometry and a bounded UI chart. Use screen-space GFX metadata only for deliberately screen-anchored overlays.

## Required modules and APIs
`frameCraft` (`GAME`, `SCENE`, `SCENE_BUILD`, `ENTITY`, `RULE`, `START`); `frameCraftGFX` (`P_LINE`, `set_gfx`); `frameCraftUI` (`LineChart`, `UI_TEXT`).

## Minimal working code skeleton
```python
import math
import frameCraft as fc
import frameCraftGFX as gfx
import frameCraftUI as ui

fc.GAME("Signal Visualization", window=(640, 480), background=(12, 18, 30))
fc.SCENE("main")

@fc.SCENE_BUILD("main")
def build(ctx):
    trace = fc.ENTITY("trace", pos=(0, 0))
    trace.data["gfx_screen_space"] = True
    chart = ui.LineChart("signal", (36, 280, 568, 160), title="Signal", limit=160,
                         minimum=-1.2, maximum=1.2)
    ctx.vars["trace"] = trace
    ctx.vars["chart"] = chart

    def update(c):
        points = []
        start = c.time - 4.0
        for i in range(80):
            t = start + i * 4.0 / 79.0
            y = math.sin(t * 3.0)
            points.append((36 + i * 568.0 / 79.0, 130 - y * 90))
        parts = []
        for i in range(1, len(points)):
            a, b = points[i - 1], points[i]
            parts.append(gfx.P_LINE(a[0], a[1], b[0], b[1], color=(60, 210, 245), width=2))
        gfx.set_gfx(c.vars["trace"], parts)
        c.vars["chart"].add(c.time, math.sin(c.time * 3.0))
    fc.RULE(update)

fc.START()
```

## Common mistakes
- Mixing world-space and screen-space coordinates or enabling camera behavior unintentionally.
- Treating particles or visual effects as measured scientific results.
- Rebuilding chart objects every frame instead of adding samples to one chart.
- Using unbounded history; set an appropriate chart `limit`.
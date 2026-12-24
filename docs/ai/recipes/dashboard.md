# Dashboard

## Purpose
Present live application measurements in a compact, readable dashboard with a metric and history chart.

## Recommended architecture
Use Core to own the scene and model update, and UI to render text and charts. Keep model data in `ctx.vars`; create the chart and text once in the builder and append bounded samples during updates.

## Required modules and APIs
`frameCraft` (`GAME`, `SCENE`, `SCENE_BUILD`, `RULE`, `START`); `frameCraftUI` (`UI_THEME_PRESET`, `Metric`, `LineChart`, `UI_TEXT`).

## Minimal working code skeleton
```python
import frameCraft as fc
import frameCraftUI as ui

fc.GAME("Dashboard", window=(720, 480), background=(16, 23, 34))
fc.SCENE("main", value=0.0)

@fc.SCENE_BUILD("main")
def build(ctx):
    ui.UI_THEME_PRESET("dark")
    ui.UI_TEXT("title", 24, 18, "LIVE SENSOR", size=24)
    ui.Metric("reading", (24, 64, 200, 70), "Value", "value",
              fmt=lambda v: "%.2f" % v)
    chart = ui.LineChart("history", (24, 150, 672, 290),
                         title="Recent samples", limit=120)
    ctx.vars["chart"] = chart

    def update(c):
        c.vars["value"] = 0.5 + 0.4 * (1 if int(c.time * 2) % 2 else -1)
        if c.time - c.vars.get("last_sample", -1) >= 0.1:
            c.vars["last_sample"] = c.time
            c.vars["chart"].add(c.time, c.vars["value"])
    fc.RULE(update)

fc.START()
```

## Common mistakes
- Treating dashboard components as interactive hit regions; use Core `VBUTTON` for input.
- Registering charts or UI repeatedly inside a frame rule.
- Forgetting chart history is bounded by `limit` and uses screen-space rectangles.
- Assuming the dashboard calculates domain measurements; model logic must supply values.
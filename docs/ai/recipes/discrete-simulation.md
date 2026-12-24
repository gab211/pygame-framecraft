# Discrete Simulation

## Purpose
Demonstrate a compact grid-based cellular process with deterministic, inspectable state updates.

## Recommended architecture
Use Core `BOARD` storage for discrete state and a single rule for updates. Apply changes to a separate next-state buffer so each generation reads only the previous generation. Use UI for a small status display.

## Required modules and APIs
`frameCraft` (`GAME`, `SCENE`, `SCENE_BUILD`, `BOARD`, `BOARD_GET`, `BOARD_SET`, `RULE`, `START`); `frameCraftUI` (`UI_TEXT`).

## Minimal working code skeleton
```python
import frameCraft as fc
import frameCraftUI as ui

W, H = 24, 14
fc.GAME("Discrete Simulation", window=(640, 480), tile=24,
        background=(15, 20, 28))
fc.SCENE("main", generation=0)

@fc.SCENE_BUILD("main")
def build(ctx):
    fc.BOARD("cells", W, H, default=0)
    # A finite seed pattern; all other cells remain zero.
    for x, y in ((11, 6), (12, 6), (13, 6), (12, 5), (13, 7)):
        fc.BOARD_SET("cells", x, y, 1)
    ui.UI_TEXT("generation", 8, 8,
               bind=lambda c: "Generation: %d" % c.vars["generation"])

    def update(c):
        if c.time - c.vars.get("last", 0) < 0.15:
            return
        c.vars["last"] = c.time
        next_cells = []
        for y in range(H):
            for x in range(W):
                count = 0
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        if dx or dy:
                            count += fc.BOARD_GET("cells", x + dx, y + dy, 0)
                alive = fc.BOARD_GET("cells", x, y, 0)
                next_cells.append((x, y, int(count == 3 or (alive and count == 2))))
        for x, y, value in next_cells:
            fc.BOARD_SET("cells", x, y, value)
        c.vars["generation"] += 1
    fc.RULE(update)

fc.START()
```

## Common mistakes
- Updating cells in place while still calculating the same generation.
- Assuming out-of-bounds board reads wrap; this skeleton explicitly uses a zero default.
- Confusing `BOARD` values with rendered tilemaps; board storage alone does not display cells.
- Using an unbounded update loop instead of elapsed frame time.
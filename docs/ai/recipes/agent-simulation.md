# Agent Simulation

## Purpose
Model a small population of autonomous agents moving toward a shared goal and visualize their state.

## Recommended architecture
Use Core for entities, tags, frame rules, and the documented simple `MOVE_TO` behavior; use GFX for procedural agents and UI for status. Keep decision logic explicit and avoid describing movement helpers as advanced planning.

## Required modules and APIs
`frameCraft` (`GAME`, `SCENE`, `SCENE_BUILD`, `ENTITY`, `RECT`, `MOVE_TO`, `RULE`, `START`); `frameCraftGFX` (`robot`, `set_gfx`); `frameCraftUI` (`UI_TEXT`).

## Minimal working code skeleton
```python
import frameCraft as fc
import frameCraftGFX as gfx
import frameCraftUI as ui

fc.GAME("Agent Simulation", window=(640, 480), background=(20, 28, 40))
fc.SCENE("main", reached=0)

@fc.SCENE_BUILD("main")
def build(ctx):
    goals = [(520, 80), (520, 240), (520, 400)]
    for i in range(3):
        agent = fc.ENTITY("agent" + str(i), pos=(70, 90 + i * 140), tag="agent")
        fc.RECT(agent.name, 28, 28)
        gfx.set_gfx(agent, gfx.robot(size=32))
    ui.UI_TEXT("status", 12, 12, bind=lambda c: "Agents: %d" % len(c.all_tag("agent")))

    def update(c):
        for i, goal in enumerate(goals):
            name = "agent" + str(i)
            entity = c.E(name)
            if entity is not None and abs(entity.x - goal[0]) + abs(entity.y - goal[1]) > 6:
                fc.MOVE_TO(name, goal[0], goal[1], speed=85, tolerance=6)
    fc.RULE(update)

fc.START()
```

## Common mistakes
- Claiming `MOVE_TO` provides general planning or obstacle avoidance; it is a simple movement helper.
- Recomputing path searches every frame when a tile board and `NAVIGATE` would fit better.
- Assuming entities have an `angle` field; store custom state in `data` or use GFX transforms.
- Re-registering agents or UI in the update rule.
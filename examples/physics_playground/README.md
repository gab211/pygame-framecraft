# Physics Playground

A compact, declarative rigid-body sandbox built with SimSpec 0.1. Bodies begin moving immediately and interact with a floor, platforms and sloped ramps.

## Demonstrated engine features

- Dynamic circles, boxes, rotated boxes and convex polygons against static obstacles.
- Gravity, differing masses, restitution and friction; selected boxes and polygons rotate.
- Fixed-step collision simulation and SimSpec keyboard/virtual-button controls.

## Run

From the repository root, install the checkout and its Pygame dependency if needed, then run:

```bash
python -m pip install -e .
python examples/physics_playground/main.py
```

## Controls

| Input | Action |
| --- | --- |
| Space | Pause / resume |
| R | Reset to the initial moving arrangement |
| - / + | Decrease / increase gravity |

The view reports run/pause state and current gravity. Gravity controls update the Physics world immediately; Reset restores the configured starting arrangement.

## Files and technical notes

- `main.py` loads the adjacent JSON file, constructs `frameCraftSim.Simulation`, binds bodies to Core entities with public Physics/GFX/UI APIs and starts the regular frameCraft runner. Rotated boxes render as transformed polygons; this avoids depending on `Entity.angle`, which Core's slotted entity API does not provide. It does not own a game loop.
- `sandbox.json` is the complete, validated SimSpec configuration: world/view, bodies, materials, parameter, actions and controls.

Physics coordinates are y-up world units; the Sim view maps them to screen pixels. All bodies are described as data; there are no external images or additional runtime dependencies.

## API documentation

- [Sim API](../../docs/api/sim.md)
- [SimSpec overview](../../docs/simspec/overview.md) and [schema reference](../../docs/simspec/schema-reference.md)
- [Physics API](../../docs/api/physics.md)
- [Core runtime](../../docs/api/core.md)
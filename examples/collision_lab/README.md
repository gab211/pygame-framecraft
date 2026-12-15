# Collision Lab

Three repeatable, zero-gravity collision experiments using the public `frameCraftPhysics` API: circle-circle, circle-rectangle, and an off-center circle impact on a rotation-enabled rectangle.

## Demonstrated engine features

- Defined initial positions, velocities, masses, restitution and friction.
- `World.step`, collision lifecycle events and `ContactInfo` snapshots.
- Velocity arrows, representative contact point, contact normal, approach speed and normal impulse; the latest contact remains displayed after the event frame.
- Angular response of a free-rotation box in the off-center experiment.

## Run

From the repository root:

```bash
python -m pip install -e .
python examples/collision_lab/main.py
```

## Controls

| Input | Action |
| --- | --- |
| Left / A | Previous collision setup (starts its experiment) |
| Right / D | Next collision setup (starts its experiment) |
| Space | Pause / resume |
| R | Reset and repeat the selected experiment |

## Files and technical notes

- `main.py` constructs each world with public Physics bodies, advances it from a frameCraft scene rule, and renders body/contact geometry with frameCraftGFX and frameCraftUI. Convex vertices are recalculated from the Physics body each frame, so rotated bodies visibly rotate without relying on unsupported entity rotation properties. frameCraft owns the standalone event loop.
- The latest `ContactInfo` is copied into scene state when a `begin` or `stay` event occurs, preserving the readout after the event queue refreshes.
- Physics uses y-up coordinates; the display maps these to screen pixels. No external images or additional runtime dependencies are used.

## API documentation

- [Physics API](../../docs/api/physics.md)
- [Core runtime and scene hooks](../../docs/api/core.md)
- [GFX primitives](../../docs/api/gfx.md)
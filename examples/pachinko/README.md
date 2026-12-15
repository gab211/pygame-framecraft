# Pachinko – Endless Marble Machine

A continuously running, portrait-format pachinko reference. Eighteen colorful marbles move through staggered pegs, slanted solid ramps, a polygon bumper and a shared funnel exit. Marbles are reused after reaching the exit sensor.

## Demonstrated engine features

- Declarative SimSpec 0.1 Physics world, body materials, variables, controls and sensor/collision effects.
- Circle, rotated-box and convex-polygon contacts; Physics sensor lifecycle events.
- frameCraftPhysics fixed-step world update and public body position/velocity APIs.
- frameCraftGFX/GFX primitives and declarative SimSpec effect actions.
- A small event consumer recycles existing marble bodies, keeping the body pool fixed at 18.

## Run

From the repository root:

```bash
python -m pip install -e .
python examples/pachinko/main.py
```

## Controls

| Input | Action |
| --- | --- |
| Space | Pause / resume |
| R | Reset the SimSpec world and run counter |

The matching on-screen virtual controls are clickable/touchable.

## Files and technical notes

- `sandbox.json` is the authoritative SimSpec 0.1 configuration and is validated before runtime setup.
- `main.py` creates the SimSpec simulation, binds Physics shapes to Core entities for rendering, advances the model inside Core's managed loop and consumes only sensor events after an actual fixed step.
- The sensor event declaratively increments the SimSpec `runs` variable and emits a sparse shockwave. The controller identifies the overlapping marble, relocates that same body above the peg field and gives it a small randomized launch velocity.
- A simple age/out-of-bounds recovery prevents a stalled or escaped marble from counting as a successful run. The number of Physics bodies remains constant.
- Physics coordinates are y-up; rendering maps them into screen pixels. All artwork is procedural.

## API documentation

- [Sim API](../../docs/api/sim.md)
- [SimSpec schema reference](../../docs/simspec/schema-reference.md)
- [Physics API](../../docs/api/physics.md)
- [GFX API](../../docs/api/gfx.md)
- [Core lifecycle and controls](../../docs/api/core.md)
- [Physics simulations guide](../../docs/guides/physics-simulations.md)
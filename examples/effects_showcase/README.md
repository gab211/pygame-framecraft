# Effects Showcase

An interactive, procedural gallery for all nine built-in `frameCraftGFX` particle profiles, plus a small registered custom profile. Effects remain visual-only; no Physics bodies are created for particles.

## Demonstrated engine features

- The nine stock profiles and custom `gfx.register_effect(...)` profiles.
- One-shot `gfx.effect(...)` with intensity, size and duration controls.
- Continuous `gfx.emitter(...)` sources, repositioning, stopping and reset.
- Core-managed scene/update/render lifecycle and virtual buttons; no second game loop.

## Run

From the repository root:

```bash
python -m pip install -e .
python examples/effects_showcase/main.py
```

## Controls

| Input | Action |
| --- | --- |
| 1–9 | Select a built-in effect |
| 0 | Select the custom Aurora profile |
| Left / Right or A / D | Cycle through profiles |
| Enter | Emit a one-shot burst |
| Up / Down | Increase / decrease intensity |
| + / - | Increase / decrease size |
| [ / ] | Decrease / increase duration |
| E | Start / stop the continuous sparks emitter |
| Arrow keys | Move the emitter while it is active |
| R | Clear all particles and emitters |

The numbered on-screen virtual buttons can also be clicked/touched to select profiles.

## Files and technical notes

- `main.py` configures one frameCraft scene, updates effects from a scene rule and lets Core's renderer draw the GFX particle layer.
- The custom Aurora profile uses documented profile properties. All particle coordinates are screen pixels.
- Pygame is the only runtime dependency beyond frameCraft; no image files are used.

## API documentation

- [GFX API and effect profiles](../../docs/api/gfx.md)
- [Core scene lifecycle and controls](../../docs/api/core.md)
- [Visual effects guide](../../docs/guides/visual-effects.md)
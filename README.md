# frameCraft – Build. Simulate. Explore.

frameCraft is an independent open-source Python framework for educational 2D games, physics and interactive experiments. It builds on Pygame for presentation while its physics and simulation modules can also run headlessly.

## The five modules

| Module | Purpose |
| --- | --- |
| `frameCraft` | Game configuration, scenes, entities, input, rules and runtime |
| `frameCraftGFX` | Entity graphics, drawing primitives and visual particle effects |
| `frameCraftUI` | Anchored text overlays and context-bound display |
| `frameCraftPhysics` | Independent 2D rigid-body physics, contacts, sensors and raycasts |
| `frameCraftSim` | SimSpec 0.1 experiments, controls, measurements, randomness and statistics |

## Documentation

Start at the [documentation index](docs/index.md). It links the [getting-started guide](docs/getting-started.md), [architecture](docs/architecture.md), full [API reference](docs/api/core.md), [SimSpec reference](docs/simspec/overview.md), practical [guides](docs/guides/game-development.md), [AI Engine Contract](docs/ai/engine-contract.md) and [AI Generation Guidelines](docs/ai/generation-guidelines.md), and [runtime integration notes](docs/integration/coderoom.md).

## Installation and quick start

Install the published distribution with:

```bash
pip install pygame-framecraft
```

To update:

```bash
pip install --upgrade pygame-framecraft
```

In a checkout, install the package with `python -m pip install -e .`. Pygame is a dependency for Core/GFX/UI; Physics and Sim can be used headlessly.

```python
import frameCraft as fc

fc.GAME("My game", window=(640, 400), fps=60)
fc.SCENE("main")

@fc.SCENE_BUILD("main")
def build(ctx):
    fc.ENTITY("player", (320, 200), tag="player")
    fc.RECT("player", 40, 40)

fc.START()
```

See [Getting started](docs/getting-started.md) for a complete walkthrough.

## Examples and tests

Legacy: [Breakout](examples/breakout/README.md), [Flappy](examples/flappy/README.md), [Frogger](examples/frogger/README.md), and [Space Invaders](examples/space_invaders/README.md).

New: [Physics Playground](examples/physics_playground/README.md), [Collision Lab](examples/collision_lab/README.md), [Effects Showcase](examples/effects_showcase/README.md), [Pachinko](examples/pachinko/README.md), [Robot Sensors](examples/robot_sensors/README.md), [Traffic Lab](examples/traffic_lab/README.md), [Braking Lab](examples/braking_lab/README.md), and [Casino Lab](examples/casino_lab/README.md).

## Runtime notes

Regular Python with Pygame is the locally supported development path. Integration of the extended engine with CodeRoom has been manually confirmed; this does not establish compatibility of every desktop API or every example under Skulpt. Host-driven Core execution exposes `FC_BOOT`, `FC_STEP` and `FC_DRAW`. See [CodeRoom integration](docs/integration/coderoom.md).

frameCraft is independent of and not affiliated with the Pygame project. See [CONTRIBUTING.md](CONTRIBUTING.md) and [LICENSE](LICENSE).
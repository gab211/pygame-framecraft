# frameCraft documentation

frameCraft is an educational Python framework for games, physical models and experiments. These pages describe the checked-in implementation; source code is authoritative where older examples or prose disagree.

## Start here
- [Getting started](getting-started.md) — installation and first runnable game.
- [Architecture](architecture.md) — modules and runtime lifecycle.
- API: [Core](api/core.md), [GFX](api/gfx.md), [UI](api/ui.md), [Physics](api/physics.md), [Sim](api/sim.md).
- SimSpec 0.1: [overview](simspec/overview.md), [schema reference](simspec/schema-reference.md), [valid examples](simspec/examples.md).
- Guides: [game development](guides/game-development.md), [physics](guides/physics-simulations.md), [sandboxes](guides/interactive-sandboxes.md), [effects](guides/visual-effects.md), [sensors and robotics](guides/sensors-and-robotics.md), [random experiments](guides/random-experiments.md).
- Integration: [CodeRoom](integration/coderoom.md), [Skulpt compatibility](integration/skulpt-compatibility.md).
- Runnable references: [Physics Playground](../examples/physics_playground/README.md), [Collision Lab](../examples/collision_lab/README.md), [Effects Showcase](../examples/effects_showcase/README.md), [Pachinko – Endless Marble Machine](../examples/pachinko/README.md), [Robot Sensors](../examples/robot_sensors/README.md), [Traffic Lab](../examples/traffic_lab/README.md).

The framework has five modules: Core (`frameCraft`), drawing/effects (`frameCraftGFX`), text UI (`frameCraftUI`), independent physics (`frameCraftPhysics`) and declarative simulation (`frameCraftSim`).
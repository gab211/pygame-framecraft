# frameCraft documentation

frameCraft is an educational Python framework for interactive games, procedural graphics, responsive interfaces, 2D physical models, sensor experiments and repeatable simulations. These pages describe the checked-in implementation; source code is authoritative where older examples or prose disagree.

## Start here
- [Getting started](getting-started.md) — installation and first runnable game.
- [Architecture](architecture.md) — modules and runtime lifecycle.
- API: [Core](api/core.md) — scenes, input, tiles and runtime; [GFX](api/gfx.md) — generators and effects; [UI](api/ui.md) — layout, charts and dashboards; [Physics](api/physics.md) — independent solver; [Sim](api/sim.md) — SimSpec, bindings and experiments.
- SimSpec 0.1: [overview](simspec/overview.md), [schema reference](simspec/schema-reference.md), [valid examples](simspec/examples.md).
- Guides: [game development](guides/game-development.md), [physics](guides/physics-simulations.md), [sandboxes](guides/interactive-sandboxes.md), [effects](guides/visual-effects.md), [sensors and robotics](guides/sensors-and-robotics.md), [random experiments](guides/random-experiments.md).
- Integration: [CodeRoom](integration/coderoom.md), [Skulpt compatibility](integration/skulpt-compatibility.md).
- AI generation: [Engine contract](ai/engine-contract.md) — standalone normative technical reference; [generation guidelines](ai/generation-guidelines.md) — architecture choice, pedagogy, quality and compatibility strategy.
- Runnable legacy games: [Breakout](../examples/breakout/README.md), [Flappy](../examples/flappy/README.md), [Frogger](../examples/frogger/README.md), [Space Invaders](../examples/space_invaders/README.md).
- Runnable references: [Physics Playground](../examples/physics_playground/README.md), [Collision Lab](../examples/collision_lab/README.md), [Effects Showcase](../examples/effects_showcase/README.md), [Pachinko – Endless Marble Machine](../examples/pachinko/README.md), [Robot Sensors](../examples/robot_sensors/README.md), [Traffic Lab](../examples/traffic_lab/README.md), [Braking Lab](../examples/braking_lab/README.md), [Casino Lab](../examples/casino_lab/README.md).

The framework has five modules: Core (`frameCraft`) owns scenes, entities, input and rendering orchestration; GFX (`frameCraftGFX`) provides procedural geometry, backgrounds and visual effects; UI (`frameCraftUI`) provides responsive layout, text, dashboards and charts; Physics (`frameCraftPhysics`) is a Pygame-independent 2D solver; Sim (`frameCraftSim`) validates SimSpec 0.1 and orchestrates measurements, parameter bindings and experiment series. Core/GFX/UI need a Pygame-compatible rendering host; headless Physics and Sim do not.
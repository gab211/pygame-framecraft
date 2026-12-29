# Architecture and lifecycle

## Modules and boundaries

| Module | Owns | Boundary |
|---|---|---|
| `frameCraft` | Configuration, scenes, Core entities, input, callbacks, tilemaps, camera, audio facade and frame/render loop | Pixel-oriented Core state; optional Pygame-compatible runtime. |
| `frameCraftGFX` | Entity-local part descriptions, transforms, procedural generators, backgrounds, particles and trails | Draw descriptions/effects, not physical bodies. |
| `frameCraftUI` | Layout, viewport mapping, text registry, styles/themes, dashboard components and charts | Screen-space presentation; UI does not create interaction hit regions. |
| `frameCraftPhysics` | Bodies, forces, fixed-step world, contacts, sensors and raycasts | Independent y-up world; SI units recommended, not enforced. |
| `frameCraftSim` | Closed SimSpec 0.1 validation, Physics orchestration, bindings, measurements, history/statistics and experiment trials | Headless model path; `install()` crosses into Core/GFX/UI. |
| `frameCraftAgent` | Optional agent adapter for selected scalar observations/metrics, declared actions, bounded ticks, evaluation, traces and strategy comparison | Uses an existing `frameCraftSim.Simulation`; does not replace `ExperimentSeries` or provide an AI service. |

Core, GFX and UI rely on compatible Pygame behavior for rendering. Physics and headless Sim do not import Pygame. Host integrations may provide only a subset; desktop behavior does not prove Skulpt/CodeRoom support.

## Application lifecycle

1. Configure with `GAME`, register/select a `SCENE`, and register its `SCENE_BUILD` callback.
2. Standalone `START()` initializes/runs Pygame. In hosted mode the host owns display, events and loop, calling `FC_BOOT`, `FC_STEP(events,dt)`, and `FC_DRAW(screen)`.
3. Scene builder constructs entities, controls, board definitions, UI and rules. Scene-owned state should be recreated on rebuild.
4. `FC_RESET`/`GOTO` rebuild runtime collections; configuration and module-global UI theme are distinct persistent state. `FC_BOOT` clears Core globals.

## Frame update

Normal update processes input edges and held state, frame time, transient effects, timers, entity/platformer/navigation updates, property/frame animations, scheduler, sound sequences, rules, AABB collision callbacks, tile interactions and camera effects/follow. A scene-generation change, stop, pause or transition can end later stages. Paused frames set frame `dt` to zero and run pause rules; transition frames only process input and transition state.

Physics has its own accumulator and fixed-step `World.step(dt,on_tick=None)`; Core does not automatically step or resolve Physics bodies. Sim advances its Physics world only through `Simulation.update(dt)` or `single_step()`. The installed Sim scene registers an update rule; do not also advance that same Simulation from another rule.

## Render order and coordinates

Core clears the screen, draws procedural background, visible tilemaps, trails and entities, then GFX effects, virtual buttons, UI text, UI charts, flash and transition overlay. Tilemaps/trails/entities follow their respective registration/insertion order; GFX parts use ascending z. UI text and charts have separate ascending-z passes; charts draw after all text.

Core uses screen pixel coordinates with origin top-left and y downward. Pixel Entity `x/y` is center; tile Entity `x/y` is grid cell. GFX offsets are local to entity anchor unless explicitly screen-space. UI is screen-space or an entity-relative offset. Physics uses x-right/y-up world coordinates, so map explicitly (often with `EntityBinding`, which is one-way). Responsive `Viewport` and layout helpers handle screen rectangles; they do not alter Physics coordinates.

## Reset and ownership

Core owns the active scene context and its entities/rules/input. GFX owns module-level effect state and entity GFX data; UI owns module-level item/chart/theme registries. Core reset clears scene UI and effects through available integration hooks, resets scene runtime and reconstructs registrations. UI theme state is global and should be selected per scene. Sim reset rebuilds its Physics world, RNG, variables, event/timer state, history and statistics, then refreshes bindings. Physics world state is independent unless the application explicitly calls `reset_events` or reconstructs bodies/world.

For signatures and return contracts see [Core](api/core.md), [GFX](api/gfx.md), [UI](api/ui.md), [Physics](api/physics.md), [Sim](api/sim.md) and [Agent](api/agent.md). AI-oriented standalone references: [Engine Contract](ai/engine-contract.md) and [Generation Guidelines](ai/generation-guidelines.md).
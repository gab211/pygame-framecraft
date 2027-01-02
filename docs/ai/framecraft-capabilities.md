# frameCraft Capability Manifest

Compact capability map for AI agents building games, simulations, interactive applications, and experiments with frameCraft. The implementation is authoritative; use the linked contract and API documents for exact signatures and limits. The thematic index at `docs/ai/framecraft-topics.json` enables targeted access to relevant sections of this existing documentation.

## 1. What is frameCraft?

frameCraft is a lightweight educational Python framework for interactive applications using a Pygame-compatible API. Its Core module provides a scene-oriented application model, entities, input, frame callbacks, and rendering orchestration. Pygame is optional at import time, but Core boot/drawing and GFX/UI rendering need a compatible host. Standard CPython plus Pygame supports standalone execution; a host may instead own the loop and call Core hooks. The same application API does not guarantee identical host feature support.

## 2. Supported application types

Choose these patterns when their documented mechanisms fit:

- **Arcade and top-down games:** entities, rules, actions, AABB overlap callbacks, camera, animation, audio, and effects.
- **Platform games:** tilemaps, tile collision, ladders, and the built-in platformer controller.
- **Grid-based, puzzle, and strategy games:** boards/tilemaps, cooldown-limited movement, tile interactions, navigation/pathfinding, and scene transitions.
- **Interactive visualizations, educational experiments, and learning environments:** custom Core rules/models with UI text, responsive layout, charts, adjustable parameters, and measurements.
- **2D physics simulations:** standalone Physics worlds or SimSpec-driven models, optionally rendered through Core/GFX/UI.
- **Scientific dashboards:** UI panels, metrics, status, legends, bars, charts, and data supplied by application/model logic.

These are capability-based patterns, not claims of specialized genre systems. For example, Core overlap is not physical collision response, and dashboards display data but do not calculate scientific models.

## 3. Module overview

| Module | Responsibility and key capabilities | Choose it when… |
|---|---|---|
| `frameCraft` | Scenes/lifecycle, entities, rules/timers, action input and virtual buttons, simple movement/AABB overlap, camera, boards/tilemaps, platformer/navigation helpers, transitions, audio facade. | You need the application/game loop and ordinary interactive logic. |
| `frameCraftGFX` | Procedural geometry, entity transforms, visual particle effects/emitters, trails, drawing helpers. | You need entity visuals or presentation effects beyond Core sprites/shapes. |
| `frameCraftUI` | Responsive layout/viewport, text binding and styles/states/themes, dashboard components, line charts. | You need HUD, controls layout, or data presentation; hit-tested virtual buttons remain Core APIs. |
| `frameCraftPhysics` | Pygame-independent 2D bodies, fixed-step worlds, forces, contacts/sensors, raycasts, one-way entity binding. | Physical body interactions are part of the model. |
| `frameCraftSim` | Validated SimSpec, Physics orchestration, actions/events, parameters, measurements/history/statistics, experiment series, optional Core installation. | The model fits its closed declarative schema and benefits from repeatable parameterized trials. |
| `frameCraftAgent` | Optional adapter for a `frameCraftSim.Simulation`: explicitly allowed actions, scalar observations/metrics, bounded ticks, run metadata, evaluation, traces and seeded strategy comparisons. | You need local controller decisions and comparable agent trials; it does not supply an AI service or replace parameter sweeps. |

## 4. Architecture selection

- **Core only** is sufficient for game rules, simple motion, grid logic, algorithms, lessons, and custom models whose display can use Core entities. Add modules only for required presentation or physical-model capabilities.
- Add **GFX** for procedural entity artwork, transforms, particles, backgrounds, or trails. Add **UI** for readable HUD/text, responsive geometry, widget styling, dashboards, or charts. UI dashboard components display only; use Core `VBUTTON` for pointer/keyboard action input.
- Use **Physics directly** when you need rigid-body shapes, forces/impulses, collision resolution, sensors, contact events, or raycasts but want to own model/update/render orchestration. It has no Pygame dependency. Convert its x-right/y-up world to Core/GFX pixel x-right/y-down coordinates deliberately; `EntityBinding` is one-way.
- Use **SimSpec + `frameCraftSim`** for supported circle/box/convex-polygon worlds, supported forces/actions/events, bounded parameters, measurements, and repeat/sweep experiments. It is not a general-purpose rules language: `tasks` has no runtime behavior, and arbitrary equations/controllers belong in Python.
- Use a **custom model with frameCraft presentation** when science/domain equations, units, numerical methods, data acquisition, or derived measurements do not fit SimSpec/Physics. Keep model state/update logic explicit; use Core for interaction and GFX/UI for display. Do not present illustrative effects as model evidence.
- Prefer existing public helpers when semantics match (for example `FIND_PATH`, `PLATFORMER`, `ANIMATE`, `Layout`, or `ExperimentSeries`) instead of duplicating them. Implement custom logic when the built-in abstraction is too limited or has different semantics; do not mistake Core AABB overlaps or movement helpers for rigid-body physics.
- Let the selected runtime own exactly one frame loop and update each managed system once. `Simulation.install()` registers an update rule: do not also call `Simulation.update()` from another rule.

## 5. Task to API mapping

Names below are public APIs; use the module shown. This is a routing index, not a complete signature reference.

| Task | Module | Relevant public APIs |
|---|---|---|
| Application setup, scenes, lifecycle | `frameCraft` | `GAME`, `SCENE`, `SCENE_BUILD`, `FC_BOOT`, `FC_STEP`, `FC_DRAW`, `START`, `GOTO`, `RESET` |
| Game loop, update rules, timers | `frameCraft` | `RULE`, `PAUSE_RULE`, `EVERY`, `AFTER`, `SEQUENCE`, `ctx.dt` |
| Entities and movement | `frameCraft` | `ENTITY`, `RECT`, `SPRITE`, `VEL`, `GRID_STEP`, `MOVE_TO`, `CHASE`, `FLEE`, `WANDER`, `PATROL` |
| Input, action bindings, virtual buttons | `frameCraft` | `BIND`, `ctx.down`, `ctx.pressed`, `VBUTTON`, `VBUTTON_SHOW`, `VBUTTON_ENABLE` |
| Collision detection and simple zones | `frameCraft` | `ON_COLLIDE`, `ZONE`, `ctx.in_zone`, `ctx.bounce`, `ctx.bounce_walls` |
| Camera, coordinate conversion, scrolling | `frameCraft` | `CAMERA`, `CAMERA_FOLLOW`, `CAMERA_MOVE`, `CAMERA_ZOOM`, `CAMERA_SHAKE`, `WORLD_TO_SCREEN`, `SCREEN_TO_WORLD` |
| Tilemaps, grids, tile interactions | `frameCraft` | `BOARD`, `TILEMAP`, `TILE_DEFINE`, `TILE_GET`, `TILE_SET`, `TILE_COLLISION`, `ON_TILE`, `COLLECT`, `OPEN_DOOR` |
| Platformer mechanics | `frameCraft` | `PLATFORMER`, `JUMP`, `GROUNDED`, `ON_LADDER`, `TOUCHING_WALL`, `TOUCHING_CEILING` |
| Navigation and pathfinding | `frameCraft` | `NEIGHBORS`, `FIND_PATH`, `FOLLOW_PATH`, `NAVIGATE`, `NAVIGATION_STATUS`, `LINE_OF_SIGHT`, `TILE_RAYCAST` |
| Animation and scene transitions | `frameCraft` | `ANIMATE`, `ANIMATE_GFX`, `ANIMATE_SPRITE`, `TRANSITION`, `IS_TRANSITIONING`, `FLASH` |
| Audio | `frameCraft` | `AUDIO_AVAILABLE`, `SOUND`, `TONE`, `SOUND_SEQUENCE`, `STOP_SOUND`, `VOLUME` |
| Procedural graphics, reusable graphical objects | `frameCraftGFX` | `P_RECT`, `P_CIRCLE`, `P_POLY`, `P_LINE`, `P_TEXT`, `ship`, `character`, `set_gfx`, `add_gfx`, `set_transform` |
| Visual effects and trails | `frameCraftGFX` / `frameCraft` | `effect`, `register_effect`, `emitter`, `Trail`; Core registry: `TRAIL`, `TRAIL_SHOW`, `TRAIL_REMOVE` |
| Responsive layouts and viewport | `frameCraftUI` | `Layout`, `Row`, `Column`, `Grid`, `Inset`, `Anchor`, `Wrap`, `Viewport` |
| UI themes, widget states, visual effects | `frameCraftUI` | `UI_TEXT`, `UI_HIDE`, `UI_THEME`, `UI_THEME_REGISTER`, `UI_THEME_PRESET`, `UI_DRAW` |
| Dashboards and charts | `frameCraftUI` | `Panel`, `Metric`, `Status`, `Legend`, `BarAxis`, `ProgressBar`, `LineChart` |
| Physical bodies, worlds, forces, interactions | `frameCraftPhysics` | `Body`, `Circle`, `Box`, `Polygon`, `World`, `Spring`, `PairGravity`, `apply_force`, `apply_impulse`, `raycast`, `contact_info`, `sensor_events`, `EntityBinding` |
| Declarative simulations and parameter binding | `frameCraftSim` | `Simulation`, `validate`, `load_json`, `Simulation.update`, `Simulation.single_step`, `ParameterBinding`, `bind_configuration` |
| Experiment series and measurements | `frameCraftSim` | `ExperimentSeries`, `add`, `sweep`, `repeat`, `run`, `measure`, `configure_history`, `series`, `points`, `summary`, `Statistics` |
| Bounded agent runs and strategy comparison | `frameCraftAgent` | `AgentEnvironment`, `reset`, `observe`, `action`, `step`, `advance`, `run_info`, `configure_evaluation`, `configure_metrics`, `configure_trace`, `trace`, `result`; `AgentComparison`, `add`, `run`, `results`, `summary`, `clear` |

## 6. Documentation routing

| Information needed | Documentation file |
|---|---|
| Public contract, runtime boundaries, signatures and common mistakes | `docs/ai/engine-contract.md` |
| Architecture choices, quality and generation safeguards | `docs/ai/generation-guidelines.md` |
| Core lifecycle, input, entities, maps, navigation, audio | `docs/api/core.md` |
| Graphics, generators, effects and trails | `docs/api/gfx.md` |
| Layout, UI, themes, dashboard components and charts | `docs/api/ui.md` |
| Physics bodies, forces, world, binding and limitations | `docs/api/physics.md` |
| SimSpec, parameters, measurements and experiments | `docs/api/sim.md` |
| Agent environment and strategy comparison | `docs/api/agent.md` |

## 7. Important constraints

- Prefer documented public APIs and verify names/signatures against implementation; never invent APIs, schema keys, force types, widgets, or host services.
- Do not depend on private engine internals or mutate private registries. Use public callbacks/context and documented objects.
- Do not start a second game loop inside a host, or manually update a system already advanced by an installed Core rule.
- Respect lifecycle ownership: build scene-owned registrations once per scene build, not once per frame. Avoid duplicate updates and duplicate effect integration.
- Distinguish the **library contract** from its **host**: Pygame-compatible drawing, events, fonts, assets, audio, JSON, and other features may vary or be unavailable. Check optional capabilities and degrade safely.
- Physics is headless-capable and uses y-up coordinates; Core/GFX/UI drawing uses screen y-down coordinates. Core `solid` and AABB callbacks do not provide Physics resolution.
- `AgentEnvironment` controls an existing Simulation while it is paused between bounded steps. Its selected values must be scalar measurements; do not mutate a Simulation during an active ExperimentSeries. Use `ExperimentSeries` for parameter trials and `AgentComparison` for callable policies under shared seeds and budgets.
- Check runtime-specific restrictions separately. Compatibility-oriented syntax or successful CPython execution does not establish support in browser Python runtimes.
- Do not equate standard CPython + Pygame with any browser-based Python runtime. This manifest defines frameCraft library capabilities, not a CodeRoom Studio runtime contract; it specifies no Studio startup convention, DataLab built-in, virtual filesystem, WebMCP interface, or Skulpt implementation detail.
## Interactive presentations

Use `frameCraftPresentation` for slide decks combining explanations, results and interactive simulations. Choose Python to generate data or configure adapters programmatically; choose JSON for editable declarative slide content, with an explicit Python factory mapping for simulation code. The complete field reference, all six valid layouts, lifecycle and JSON example are in [Presentation API](../api/presentation.md). Image slides and automatic CSV loading do not exist. Keep slides short; split large tables/charts, which cannot scroll. Content and two-column bodies scroll. Initial layout of text-heavy slides can be slow in Skulpt. Use only host-supported Pygame features, and do not assume desktop filesystem or fonts exist in CodeRoom Studio.

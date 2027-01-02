# AI Generation Guidelines for frameCraft

Use the [Engine Contract](engine-contract.md) as the standalone technical authority. These guidelines describe implementation choices and quality; they do not redefine API signatures. Generate complete code for the requested runtime, and never invent APIs, SimSpec keys, widgets, force types, actions or host services.

## A. Choose the smallest suitable architecture

| Need | Preferred approach |
|---|---|
| Game rules, grid logic, algorithms, custom equations, lessons | Core (`frameCraft`) alone; add GFX/UI only when presentation needs them. |
| Procedural entity artwork, particles, camera-aware geometry | Add `frameCraftGFX`; do not add Physics solely to draw. |
| Text/HUD, responsive controls, charts and dashboards | Add `frameCraftUI`; use Core VBUTTON for actual touch input. |
| Rigid bodies, impulses, shape contacts, sensors or raycasts | `frameCraftPhysics`; it can run headlessly. |
| Reusable declarative rigid-body experiment with supported forces, controls and measurements | `frameCraftSim` + SimSpec 0.1. |
| Reproducible local policies that act on selected simulation measurements | `frameCraftAgent.AgentEnvironment` and `AgentComparison`; use identical seeds, start parameters and tick budgets. |
| Physics model plus student-authored controller, richer UI, orchestration or custom derived measurements | Hybrid: Sim owns the rigid-body world; Python/Core rules own the additional logic. Advance it exactly once per frame. |

Avoid importing/initializing modules that the application does not need. SimSpec is not a general-purpose rules language: keep unsupported algorithms and arbitrary callbacks in ordinary Python.

## B. Prefer existing framework functions

Before writing a subsystem, check the contract for an existing API:

- Use GFX procedural generators for common ships, characters, objects and props instead of large hand-authored part lists.
- Use `Layout`, `Row`, `Column`, `Grid`, `Inset`, `Anchor`, `Wrap`, and `Viewport` instead of hard-coded layout coordinates.
- Use Core camera conversion/follow rather than maintaining a second world-to-screen transform.
- Use `ANIMATE` and `ANIMATE_GFX`/`ANIMATE_SPRITE` for suitable property/frame animation.
- Use `AFTER`, `EVERY`, or `SEQUENCE` instead of blocking waits.
- Use `TILEMAP`, `TILE_DEFINE`, pathfinding and tile movement instead of rebuilding grid/navigation infrastructure.
- Use `CHASE`, `FLEE`, `WANDER`, `MOVE_TO`, and `PATROL` when their simple movement behavior matches the need; do not describe them as advanced planning.
- Use `Panel`, `Metric`, `Status`, `Legend`, `BarAxis`, `ProgressBar`, and `LineChart` for suitable dashboard/measurement presentation.
- Use `ParameterBinding` for bounded adjustable values and `ExperimentSeries` for repeatable sweeps/repetitions.
- Use `AgentEnvironment` only when the controller needs declared scalar observations and allowed actions; use `AgentComparison` for policy trials, not parameter sweeps. Trace is opt-in and comparison traces remain available from the environment, not each result row.
- Use a suitable built-in `SOUND` preset before creating a custom `TONE`.

Do not use a helper simply because it exists: prefer the smallest clear mechanism that fits the learning objective.

## C. Visual quality

- Establish a clear hierarchy: primary subject, current task/state, then supporting measurements and controls.
- Choose a compact palette with consistent semantic colors and sufficient foreground/background contrast.
- Use readable text sizes and short labels; place explanatory HUD text in UI rather than accidental entity layers.
- Align controls and labels; use consistent spacing and avoid clipping/overlap at supported viewport sizes.
- Separate world-space art, screen-space HUD and interactive controls. Use GFX `gfx_screen_space` only where screen anchoring is intended.
- Apply themes and state styles deliberately; avoid global theme leakage across scenes.
- Add animation, particles, camera shake, flash and sound only when they communicate state or feedback. Keep effects short and restrained.
- Clearly distinguish calculated model state from illustrative visual motion. Visual particles are not physical evidence.

## D. Interaction

- Bind keyboard and touch to the same semantic action names.
- Compute VBUTTON rectangles from current layout dimensions, not guessed fixed coordinates.
- Use `ctx.pressed(action)` for one-shot decisions and `ctx.down(action)` for continuous movement.
- Do not make an essential action depend only on hover.
- Provide clear pause/resume, reset and scene navigation where appropriate; preserve or reset state intentionally.
- Keep disabled and hidden controls distinct: hiding removes pointer participation; disabling suppresses the shared action from both pointer and keyboard.

## E. Performance and lifecycle

- Create entities, UI registrations, GFX part structures and assets during scene construction; do not recreate them every `RULE` call.
- Keep histories, effects and experiment plans bounded. Use configured sampling and limits.
- Avoid repeated path searches every frame; recompute after movement/obstacle/goal changes or at a deliberate cadence.
- Keep `RULE` work proportional to active game state; cache reusable calculations.
- Never use blocking loops or `sleep` in a frame callback. Use elapsed `dt` or scheduler APIs.
- Scene reset reconstructs runtime registrations; do not accumulate rules, buttons, tile handlers or UI items across repeated builds.
- Avoid updating the same `Simulation` from both its installed Core rule and another rule.

## F. Compatibility

- For standard Python/Pygame standalone, `fc.START()` owns the loop. For hosted CodeRoom execution, let the host call `FC_BOOT`, `FC_STEP`, and `FC_DRAW`; never start a nested loop.
- For Python 2/Skulpt-targeted code use conservative syntax: no f-strings, type annotations, async syntax or unverified standard-library modules.
- The source's compatibility intent is not a guarantee that every feature works in a specific Skulpt/Pygame host. Prefer procedural graphics and documented primitive drawing.
- Treat audio, image loading, font rendering, transforms, JSON and host mixer extensions as optional. Check availability or allow a no-op/fallback.
- Do not assume filesystem, network, arbitrary Pygame APIs, CodeRoom internals, DataLab packages or other external dependencies. No blanket CodeRoom Legacy/Studio feature equivalence is established by these modules.
- Keep Physics/headless Sim independent of Pygame; use Core/GFX/UI only when a compatible rendering host exists.

## G. Common generation errors and correct alternatives

| Incorrect assumption | Correct alternative |
|---|---|
| Calling `SCENE_CHANGE`, `UI_SHOW`, `UI_REMOVE`, or `get_gfx` | Use `GOTO`/`TRANSITION`, `UI_HIDE`, `UI_RESET`, and `e.data["gfx"]` via `set_gfx`/`add_gfx`. |
| Treating Core `solid=True` as a physics solver | Use Physics bodies and `World.step`, or implement an explicitly simplified Core rule. |
| Giving Core entities an `angle` field | Use `frameCraftGFX.set_angle` or a custom `data` key; Core Entity slots do not include `angle`. |
| Passing Physics y-up coordinates directly to screen y-down drawing | Use a deliberate coordinate conversion or `EntityBinding`; do not invert y twice. |
| Using `pressed` for continuous movement or `down` for one-shot reset | Use held `down` for continuous movement and rising-edge `pressed` for one-time actions. |
| Assuming invisible and disabled VBUTTON mean the same thing | Use `VBUTTON_SHOW` for visibility and `VBUTTON_ENABLE` for action suppression. |
| Calling `World.add(body, name=...)` or `remove()` | Actual signature is `world.add(name, body)`; no public `remove` is defined. |
| Calling `world.raycast(..., exclude=[body])` | `exclude` is one body object or `None`, not a list. |
| Using `Simulation.step()` or `pause(value=True)` | Use `Simulation.update(dt)`, `single_step()`, and the documented `paused` state/experiment controls. |
| Declaring measurements with `type/body/axis` | Use `{ "id": ..., "source": "body_id.x" }` or source `world.kinetic_energy`; `measurement` accepts only `id,source,unit`. |
| Adding `amount` to an `increase`/`decrease` action expecting arbitrary increments | Those actions use the parameter's configured `step`; define the step in its parameter. |
| Assuming all 2D shapes accept rotation | Circle angle is unsupported; boxes/polygons support angle, with rotation response controlled separately. |
| Treating a GFX rectangle x/y as its center | x/y are top-left offsets after anchor; center a rectangle with negative half-size offsets. |
| Expecting alpha fade on particles or automatic physics synchronization | Effects are visual-only and do not fade by alpha; synchronize through explicit bindings/updates. |
| Assuming `tasks` runs SimSpec work | It is accepted by the root catalog but has no runtime behavior. |

## H. Output checklist

- [ ] Every used API exists and belongs to the imported module.
- [ ] Signatures, defaults, accepted values and callback argument counts match the Engine Contract.
- [ ] Data types, seconds/frames, speeds, pixel/grid/world coordinates and y-axis orientation are consistent.
- [ ] Scene construction is repeatable; reset, pause and global/user state behavior is deliberate.
- [ ] No per-frame registration/resource churn or unbounded state exists.
- [ ] Presentation and interaction adapt to the target screen; controls are not hover-only.
- [ ] Optional audio, JSON, asset and host features degrade safely.
- [ ] The chosen startup path matches standalone versus host-driven runtime.
- [ ] SimSpec uses only catalogued keys/types and correct measurement `source` strings.
- [ ] Claims about physical realism, performance and host compatibility match documented limitations.
## I. Interactive presentation generation

Choose JSON for a content-driven deck that nonprogrammers can edit, and Python for dynamically calculated experiment results and adapter logic. A minimal project has `main.py` and `presentation.json`: import `Presentation`, call `Presentation.from_json("presentation.json").start()`, and run from the project directory. For simulation slides also define or import a `SimulationAdapter` subclass and pass its factory in `simulations`. See [Presentation API](../api/presentation.md) for a complete JSON example with every supported layout and exact constraints, plus lifecycle and runtime details.

Translate measured results into `table.headers`/`table.rows` or `chart.categories`/`chart.values`; labels are single-line and chart values must be finite. Do not invent file imports, image slides, chart types, or Pygame host APIs. Keep one idea per slide, readable labels and few data points; split large results. Use the existing Core loop and a single update rule per simulation. Re-entering a simulation slide creates a fresh instance. Use supported viewport handling for resizing, and avoid assuming CPython-only Pygame or filesystem features in Skulpt. Initial text layout can be comparatively slow in Skulpt.

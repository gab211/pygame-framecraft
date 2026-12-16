# AI Generation Guidelines for frameCraft

Use the [Engine Contract](engine-contract.md) as the API authority for every generated project. The installed source implementation takes precedence over prose, older snippets and assumptions about Pygame. Deliver complete, runnable code within the requested runtime; do not invent APIs, SimSpec keys, widgets, force types or simulation actions.

## Choose an implementation approach

### 1. Programmatic games

Use Core (`frameCraft`) with Python-defined entities, rules and state for games, algorithm visualizations, custom mechanics, procedural scenes, and lessons where update logic is central or does not fit SimSpec's rigid-body model. Core handles input and frame updates; GFX draws procedural geometry; UI presents changing values. Keep model state in named variables/entities and separate it from draw descriptions. This is the best fit for grid games, traffic logic/controllers, braking-distance calculations, casino trial orchestration, and custom algorithms.

### 2. Declarative SimSpec sandboxes

Use `frameCraftSim.Simulation(spec)` when the experiment is naturally a set of circle/box/convex-polygon bodies, a Physics world, supported forces, controls, measurements, presets and collision/sensor/timer actions. SimSpec makes model parameters inspectable and editable, and its standard install supplies Core controls, body bindings and simple status/measurement text. Validate structure against the closed SimSpec 0.1 vocabulary in the Engine Contract. Never express non-rigid-body rules, charts, arbitrary Python callbacks, road networks or general-purpose algorithms as fictional declarative features.

### 3. Hybrid SimSpec + Python simulations

Use a hybrid when SimSpec can own the rigid-body world and reproducible configuration, but Python must implement student-editable controllers, derived measurements, richer visual composition, orchestration, or specialized UI. Advance `Simulation.update(ctx.dt)` from a Core rule (or use its installed rule), use public Physics objects/events and public GFX/UI calls, and synchronize presentation deliberately. Avoid advancing the same simulation twice. Make it clear which values are computed by Physics, by a Python model, or only animated for visual explanation.

## Appropriate learning domains

Use programmatic or hybrid implementations for games; computer science and algorithms; mechanics and physics; robotics and ray-based sensing; traffic and controller experiments; mathematics; probability and statistics; and other STEM topics whose equations and interactions can be implemented with the existing Python APIs. Physics/SimSpec models may use only the shapes, forces, events and measurements documented in the Contract. Other STEM subjects can be modeled directly in Python with explicit equations and data; their use does not imply a built-in engine subsystem.

## Learning design requirements

- Expose a small set of meaningful parameters with clear labels, bounds, units and sensible starting values. Ensure controls actually modify the model and make reset behavior obvious.
- Separate model, presentation and controls: calculations and state transitions should be readable Python functions; GFX should visualize that state; Core input/virtual buttons should request changes; UI should report results.
- Provide an experiment loop: change a parameter, run/pause/step, observe results, reset and compare. Add presets only when they represent useful contrasting cases.
- Show informative, correctly named measurements with units and an understandable connection to the model. Distinguish instantaneous values from accumulated statistics.
- Seed random experiments and make the seed or preset selectable/displayed where repeatability matters. Use `frameCraftSim`'s RNG/statistics API when suitable; for custom Python randomness use only standard-library facilities confirmed available in the target runtime, and disclose reproducibility assumptions.
- Keep Python student-readable: descriptive names, short functions, explicit intermediate quantities and comments explaining equations or deliberate simplifications. Provide clear extension points for assignments (e.g. a controller function or parameter range), not hidden engine modifications.
- State assumptions and limitations. Do not claim a simplified model is a complete real-world prediction.

## Graphics, animation and measurements

Target the clarity and finish of Traffic Lab, Casino Lab and Braking Lab: consistent palettes, legible labels, clear control hierarchy, procedural artwork with enough detail to identify objects, and deliberate feedback for state changes. Use one explicit transform between Physics world coordinates (x-right/y-up) and screen coordinates (x-right/y-down). Keep entity dimensions, local offsets and absolute screen positions distinct. For centered GFX rectangles use negative half-width/height offsets; `anchor="topleft"` instead makes offsets relative to the entity's top-left. Choose z-values intentionally, remember later Core entities can cover earlier ones, and put HUD text in UI rather than layering accidental entity labels. Update dynamic geometry from current state instead of leaving stale values on screen.

Animate for comprehension, not decoration. Use GFX particles sparingly for meaningful events (collision, braking skid, success); particles are visual-only and must never be treated as evidence of force, energy or physical debris. Distinguish physically computed motion (Physics body or explicitly implemented equations) from illustrative animation (for example a casino wheel spinning to present a sampled outcome). A visual may communicate a result but MUST NOT imply a physical process or measurement that the model did not calculate. Keep UI readable and ensure old status/contact displays are deliberately replaced or retained with an explicit “last event” meaning.

## Runtime and CodeRoom compatibility

- Write Python 2 / Skulpt-compatible syntax for CodeRoom-targeted work: avoid f-strings, annotations, async syntax, modern-only standard-library conveniences and unsupported modules. Prefer simple functions, dictionaries, lists and `%` formatting.
- Do not create a game loop or call `fc.START()` in hosted CodeRoom code. Let the host invoke Core lifecycle hooks. For desktop standalone examples, `fc.START()` is valid and owns the loop.
- Do not add unnecessary dependencies. Physics and Sim can be headless, but Core/GFX/UI require a compatible Pygame surface/font/drawing subset. Verify which features are documented for desktop versus actually supported by the CodeRoom host; do not promise host compatibility for arbitrary Pygame calls, fonts, transforms, image formats or asset loading.
- Do not assume filesystem paths, network access, image assets or arbitrary file reads are available in CodeRoom. Prefer procedural graphics and embedded configuration. Desktop asset loading is not proof of host asset support.
- Use only public APIs. Do not import private names, access Core singleton internals or rely on undocumented slotted entity fields. `EntityBinding` is one-way and only supports pixel-space entities.
- Respect lifecycle and reset: register scene build functions before startup; construct scene-owned entities in the build function; let Core own per-frame input/update/draw; reset model state, timers, RNG and visual effects intentionally. Do not leave stale bindings, duplicate update rules or obsolete UI entries after rebuilding.
- Separate documented desktop functionality from confirmed CodeRoom capability. When host behavior is uncertain, choose the portable subset and label the limitation rather than assuming or silently substituting behavior.

## Output checklist

Before delivering generated content, confirm: every API and SimSpec field/action exists in the Engine Contract; coordinate conversions and anchors are consistent; model and visualization are not conflated; all controls affect the intended state; measurements have accurate meanings and units; random behavior can be reproduced when promised; reset is complete; and the selected startup path matches standalone versus host-driven execution. Do not “fix” or extend the engine as part of generated content.
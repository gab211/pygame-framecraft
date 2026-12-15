# SimSpec 0.1 overview

SimSpec is the dictionary/JSON configuration language consumed by `frameCraftSim`. It is experimental version `0.1`, not a JSON Schema standard. `frameCraftSim.validate(spec)` is authoritative: unknown keys and unsupported values are rejected. Consult the [complete field/action reference](schema-reference.md) and [validator-accepted examples](examples.md).

A configuration describes world and view, physical objects, named parameters/variables, force models, UI controls, named actions, filtered events, measurements, tasks/presets, seed and random sources. JSON parsing is optional; the runtime itself accepts a parsed dictionary. Numeric world coordinates are y-up Physics units, distinct from screen pixels.
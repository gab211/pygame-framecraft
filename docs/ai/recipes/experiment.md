# Experiment

## Purpose
Run a repeatable parameter sweep on a declarative rigid-body model and compare measured outcomes.

## Recommended architecture
Use `frameCraftSim` with a validated SimSpec dictionary and `ExperimentSeries`. Keep the experiment headless and evaluate outcomes through declared measurements; no JSON parser, graphics host, or filesystem is needed.

## Required modules and APIs
`frameCraftSim` (`Simulation`, `ExperimentSeries`, `ExperimentSeries.sweep`, `run`, `results`). SimSpec 0.1 accepts the shown `world`, `parameters`, `objects`, and `measurements` keys.

## Minimal working code skeleton
```python
import frameCraftSim as sim

spec = {
    "schemaVersion": "0.1",
    "title": "Drop test",
    "world": {"gravity": [0, -9.81], "fixed_dt": 1.0 / 120},
    "parameters": {"restitution": {"default": 0.5, "min": 0.0,
                                    "max": 1.0, "step": 0.1}},
    "objects": [
        {"id": "floor", "type": "box", "position": [0, -1],
         "size": [8, 1], "static": True},
        {"id": "ball", "type": "circle", "position": [0, 2],
         "radius": 0.3, "mass": 1, "restitution": "$parameters.restitution"}
    ],
    "measurements": [{"id": "energy", "source": "world.kinetic_energy", "unit": "J"}]
}
model = sim.Simulation(spec)
plan = sim.ExperimentSeries(limit=12)
plan.sweep("restitution", 0.0, 1.0, 0.2)
plan.run(model, duration=1.5, measure=["energy"])

# Advance the model exactly once per external frame until trials finish.
while plan.running():
    model.update(1.0 / 60)
for result in plan.results():
    print(result["parameters"]["restitution"], result["values"]["energy"])
```

## Common mistakes
- Using unsupported SimSpec keys, force types, or measurement source names.
- Expecting `tasks` to execute; it has no runtime behavior.
- Updating a simulation both through `install()` and a second update loop.
- Editing or rerunning a finished plan without `reset()` or `clear()`.
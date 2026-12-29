# Smart Home Parameter Experiment

## Purpose
Compare a room-heating policy's energy use with time outside a comfort band.

## Recommended architecture
Keep the thermal equation and metrics in a small ordinary-Python model; use `frameCraftUI.Layout`, dashboard helpers and Core/GFX only for presentation. For a `frameCraftSim.Simulation` whose parameters and measurements are declared in SimSpec, use `ExperimentSeries` for repeatable sweeps. No KI service is needed. The repository has no public frameCraft `slider`, `number`, `param` or `measure` host API; use optional host-provided builtins only when the target runtime provides them and retain local defaults.

## Minimal ExperimentSeries pattern
```python
import frameCraftSim as sim

spec = {
    'schemaVersion': '0.1',
    'world': {'gravity': [0, 0], 'fixed_dt': 0.1},
    'parameters': {'target': {'default': 20, 'min': 16, 'max': 24, 'step': 1}},
    'variables': {'comfort': {'default': 0}},
    'objects': [],
}
model = sim.Simulation(spec)
series = sim.ExperimentSeries(limit=12)
series.add(target=18)
series.add(target=20)
series.run(model, duration=60, measure=['comfort', 'time'])
while series.running():
    model.update(1.0 / 60.0)
print(series.results())
```

For a custom thermal model, `ExperimentSeries` can still schedule model trials only when represented through supported `Simulation` parameters and values. It cannot evaluate arbitrary equations by itself. State metrics explicitly in units and compare at least two policies under the same outside temperature and duration. Keep energy and comfort visible separately; do not claim one is universally best.

## CodeRoom preparation
Use only target-host-provided experiment controls if available: `slider`/`number` for numeric inputs, `checkbox` for an option, `dropdown` for policy choice, `param` to read a registered setting, and `measure` to publish a named value. These names are not implemented as frameCraft library methods. Do not import or invent a WebMCP/DataLab interface; local execution must use plain Python defaults.
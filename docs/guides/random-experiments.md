# Random experiments

Fix a seed and preserve the same random-call sequence for repeatable trials. Use weighted `randomSources` for discrete choices, `count_result` for categorical outcomes and `observe` for numeric samples.

```python
import frameCraftSim as sim
model = sim.Simulation({"schemaVersion":"0.1", "seed":17,
    "objects":[{"id":"body", "type":"circle", "position":[0,0]}]})
outcome = model.choose(["left", "right"])
model.count_result("direction", outcome)
model.observe("distance", model.random_float(0, 1))
print(model.statistic("direction"))
print(model.statistic("distance"))
```

Numeric variance is population variance; discrete frequencies do not contribute moments. See [Sim API](../api/sim.md).
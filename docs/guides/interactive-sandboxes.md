# Interactive sandboxes

Describe a model with SimSpec, validate it, and install it into Core for visual controls; alternatively use `Simulation` headlessly.

```python
import frameCraftSim as sim
spec = {"schemaVersion":"0.1", "objects":[
    {"id":"ball", "type":"circle", "position":[0,2], "radius":0.3}],
    "controls":[], "measurements":[
        {"id":"height", "type":"position", "body":"ball", "axis":"y"}]}
model = sim.Simulation(spec)
model.update(1/60)
print(model.measure())
```

The exact field catalog is in [SimSpec reference](../simspec/schema-reference.md); do not assume unsupported schema extensions.
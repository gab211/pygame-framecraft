# SimSpec examples

Each complete dictionary below uses the required version and objects. Validate with `import frameCraftSim as sim; sim.validate(spec)`.

```python
import frameCraftSim as sim

spec = {
    "schemaVersion": "0.1",
    "title": "Drop",
    "objects": [{"id": "ball", "type": "circle", "position": [0, 3], "radius": 0.25}],
    "measurements": [{"id": "height", "source": "ball.y", "unit": "m"}]
}
assert sim.validate(spec)
```

```python
import frameCraftSim as sim

spec = {
    "schemaVersion": "0.1", "title": "Bouncing ball",
    "world": {"gravity": [0, -9.81], "bounds": [-5, -2, 5, 6]},
    "objects": [
        {"id": "floor", "type": "box", "position": [0, -1], "size": [10, 0.3], "static": True},
        {"id": "ball", "type": "circle", "position": [0, 2], "radius": 0.3, "restitution": 0.8}
    ],
    "seed": 42
}
assert sim.validate(spec)
```

```python
import frameCraftSim as sim

spec = {
    "schemaVersion": "0.1", "title": "Controlled experiment",
    "objects": [{"id": "cart", "type": "box", "position": [0, 0], "size": [1, 0.5]}],
    "parameters": {"push": {"default": 2, "min": 0, "max": 10, "step": 0.5}},
    "variables": {"sample": {"default": 0}},
    "randomSources": {"choice": {"values": [1, 2, 3], "weights": [1, 2, 1]}},
    "actions": {
        "pause": [{"type": "pause"}],
        "sample": [{"type": "sampleRandom", "source": "choice", "variable": "sample"}]
    },
    "controls": [{"label": "Pause", "action": "pause", "keys": ["space"]}],
    "measurements": [{"id": "x", "source": "cart.x", "unit": "m"}]
}
assert sim.validate(spec)
```
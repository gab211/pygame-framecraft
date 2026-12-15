# Physics simulations

The engine is independent of Pygame. Create bodies and a world in SI-recommended units, then advance with a fixed-step accumulator. A one-way `EntityBinding` converts y-up world positions to y-down Core pixels.

```python
import frameCraftPhysics as ph
world = ph.World(gravity=(0, -9.81))
ball = ph.Circle(position=(0, 3), radius=0.25, mass=1)
world.add(ball, "ball")
for _ in range(600):
    world.step(1/60)
```

See [Physics API](../api/physics.md) for units, events and solver limitations.
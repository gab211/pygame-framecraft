# Sensors and robotics

Physics sensor bodies generate overlap lifecycle events without resolving contact. Raycasts provide nearest-hit queries; use readings to choose forces or impulses in a controller.

```python
import frameCraftPhysics as ph
world = ph.World()
sensor = ph.Circle(position=(0, 0), radius=1, sensor=True)
target = ph.Circle(position=(0.5, 0), radius=0.2)
world.add(sensor, "sensor"); world.add(target, "target")
world.step(1/60)
for event in world.sensor_events:
    print(event["type"], event["sensor"])
hit = world.raycast((0, 0), (1, 0), max_distance=10, exclude=[sensor])
```

See [Physics API](../api/physics.md) for event and ray result details.
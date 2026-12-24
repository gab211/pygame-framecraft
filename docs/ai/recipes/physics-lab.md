# Physics Lab

## Purpose
Explore rigid-body motion, forces, contacts, and fixed-step integration without requiring a graphics host.

## Recommended architecture
Use `frameCraftPhysics` alone for a headless model. Construct bodies and forces once, call `World.step(dt)` once per external frame, and inspect public body fields or bounded measurements. Coordinates are x-right/y-up.

## Required modules and APIs
`frameCraftPhysics` (`World`, `Circle`, `Box`, `World.add`, `World.add_force`, `World.step`, `World.kinetic_energy`).

## Minimal working code skeleton
```python
import frameCraftPhysics as ph

world = ph.World(gravity=(0, -9.81), fixed_dt=1.0 / 120, max_steps=8,
                 bounds=(-5, -4, 5, 4))
world.add("floor", ph.Box(position=(0, -3.5), size=(10, 1), static=True))
ball = world.add("ball", ph.Circle(position=(0, 2), radius=0.35,
                                    mass=1, restitution=0.75))

elapsed = 0.0
while elapsed < 2.0:
    world.step(1.0 / 60)
    elapsed += 1.0 / 60
    if int(elapsed * 10) != int((elapsed - 1.0 / 60) * 10):
        print("t=%.1f y=%.2f vy=%.2f energy=%.2f" %
              (world.time, ball.y, ball.vy, world.kinetic_energy()))
```

## Common mistakes
- Mixing Physics y-up coordinates directly with Core's screen y-down coordinates.
- Expecting unlimited catch-up: `step` caps work at `max_steps` and tracks dropped time.
- Assuming continuous collision detection or perfectly stable stacks; discrete pairwise collision can tunnel or jitter.
- Calling `world.add(body, name=...)`; the signature is `world.add(name, body)`.
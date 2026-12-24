# Physics API (`frameCraftPhysics`)

This module depends only on Python `math`, not Pygame. World coordinates use x-right/y-up. SI units (m, s, kg, N, N·m) are recommended but not enforced. Angles and angular velocity are degrees and degrees/second. `dt` is seconds.

## Contents

- [Validation helpers](#validation-helpers)
- [Bodies](#bodies)
- [Forces](#forces)
- [Contacts and geometry](#contacts-and-geometry)
- [World](#world)
- [Core binding](#core-binding)
- [Limitations](#limitations)

## Validation helpers

| API | Signature | Return / validation |
|---|---|---|
| `number` | `number(value,name="value")` | Finite bounded float; rejects bool/non-number and magnitude outside strict `(-1e100,1e100)`. |
| `vec` | `vec(value)` | Two-component tuple; requires list/tuple length 2 and valid numbers. |
| `positive` | `positive(value,name)` | Positive float or `ValueError`. |
| `nonnegative` | `nonnegative(value,name)` | Nonnegative float or `ValueError`. |
| `length` | `length(x,y)` | Euclidean vector magnitude. |

## Bodies

```python
Body(position=(0,0), velocity=(0,0), mass=1, radius=0.5, size=None,
     static=False, restitution=0.8, friction=0.0, drag=0.0,
     gravity_scale=1.0, collision=True, angle=0, sensor=False,
     angular_velocity=0, fixed_rotation=True, angular_damping=0, inertia=None)
Circle(radius=0.5, **kwargs)
Box(size=(1,1), angle=0, **kwargs)
Polygon(vertices, angle=0, **kwargs)
```

`Body` creates a circle when `size is None`, otherwise a box. Circle angle must be zero. `Circle` forwards radius/options; `Box` sets size/angle; `Polygon` needs at least three convex, non-degenerate vertices in local coordinates and rejects concave geometry. Mass/radius/dimensions/inertia must be positive. Restitution is 0–1; friction, drag and angular damping are nonnegative. `static=True` gives zero inverse mass and zero initial velocity. Sensors detect overlaps without physical resolution. `collision=False` excludes the body from pair collision and raycast.

Body state includes `x,y,vx,vy,mass,inv_mass,static,shape,radius,width,height,angle,restitution,friction,drag,gravity_scale,collision,sensor,fixed_rotation,angular_velocity,angular_damping,inertia,inv_inertia,torque,angular_acceleration,fx,fy,ax,ay,name`; `Polygon` additionally has `vertices`.

| Method | Signature | Return / behavior |
|---|---|---|
| `set_position` | `set_position(self,value)` | Sets x/y from vector. |
| `set_velocity` | `set_velocity(self,value)` | Sets vx/vy unless static. |
| `set_angle` | `set_angle(self,value)` | Sets numeric angle; does not reject circle angle after construction. |
| `set_angular_velocity` | `set_angular_velocity(self,value)` | Applies only if inverse inertia is nonzero. |
| `apply_force` | `apply_force(self,force,point=None)` | Accumulates force for next fixed tick; optional world-space point accumulates torque. |
| `apply_impulse` | `apply_impulse(self,impulse,point=None)` | Immediately changes linear velocity; optional point may change angular velocity. Static body has zero inverse mass; angular response requires free rotation. |
| `apply_torque` | `apply_torque(self,torque)` | Adds torque if rotation is enabled. |
| `restore_rotation` | `restore_rotation(self)` | Restores `_initial_angle` and `_initial_angular_velocity` only when those attributes have been supplied by the caller/runtime; `Body` construction itself does not create them. |
| `speed` | `speed(self)` | Linear speed. |
| `momentum` | `momentum(self)` | `(mass*vx,mass*vy)`. |
| `kinetic_energy` | `kinetic_energy(self)` | Translational plus rotational energy. |

Circle inertia defaults to `0.5*m*r²`; box inertia to `m*(w²+h²)/12`; positive `inertia` overrides. Polygon inertia is computed from its vertex area/moment. `fixed_rotation=True` is default and suppresses angular response. A polygon's convex vertices are local coordinates; position is its origin.

## Forces

| API | Signature | Behavior |
|---|---|---|
| `Spring` | `Spring(a,b,stiffness,rest_length,damping=0)` | Callable force model; stiffness/rest length/damping nonnegative. |
| `Spring.__call__` | `__call__(self,world)` | Applies equal/opposite spring and damping forces. |
| `PairGravity` | `PairGravity(G=6.67430e-11,softening=0.01)` | Callable softened mutual Newtonian attraction; `G` nonnegative, softening positive. |
| `PairGravity.__call__` | `__call__(self,world)` | Applies forces for every pair in `world.bodies`. |

Custom force models may be callable as `model(world)` and can call `body.apply_force(...)`. Forces are cleared after each fixed tick; reapply persistent forces from the model each tick.

## Contacts and geometry

| API | Signature | Return |
|---|---|---|
| `world_vertices` | `world_vertices(body)` | World-space vertices for polygon or box, rotated by `body.angle`. |
| `contact` | `contact(a,b)` | `(normal_x,normal_y,penetration)` or `None`; normal points from a toward b. |
| `resolve` | `resolve(a,b,c)` | Applied normal impulse magnitude; `c` is contact tuple. |
| `ContactInfo` | `ContactInfo(a,b,point,normal,penetration,approach_speed,normal_impulse)` | Snapshot fields: `body_a,body_b,point,normal,penetration,approach_speed,normal_impulse`. |
| `SensorInfo` | `SensorInfo(a,b)` | Snapshot fields `body_a,body_b`. |

`contact` supports circles, axis-aligned boxes, rotated boxes and convex polygons. Sensor contacts are not passed to physical `resolve` by `World`.

## World

```python
World(gravity=(0,-9.81), fixed_dt=1.0/120, max_steps=8,
      bounds=None, max_bodies=128)
```

`bounds`, when provided, is `(xmin,ymin,xmax,ymax)` with positive extents. Limits: `max_steps` 1–32, `max_bodies` 1–256. Public collections/state include `bodies`, `by_name`, `forces`, `time`, `accumulator`, `dropped_time`, `contacts`, `contact_info`, `events`, `sensor_events`, and `bounds`.

| Method | Signature | Return / behavior |
|---|---|---|
| `add` | `add(self,name,body)` | Registers unique name/body; returns body. Body limit and too-large body vs bounds raise. **Argument order is name then body.** |
| `add_force` | `add_force(self,model)` | Adds callable force model; returns model. |
| `raycast` | `raycast(self,origin,direction,max_distance,exclude=None,include_sensors=False)` | Nearest hit dict `{body,point,distance,normal}` or `None`. Direction nonzero and normalized. `exclude` is one body object, not a list. |
| `reset_events` | `reset_events(self)` | Clears active contact lifecycle and unread event lists. |
| `tick` | `tick(self)` | Exactly one `fixed_dt` step using semi-implicit Euler. |
| `step` | `step(self,dt,on_tick=None)` | Nonnegative seconds; returns number of fixed ticks. Excess beyond `fixed_dt*max_steps` adds to `dropped_time`. Callback is `on_tick(world)` after each tick. |
| `kinetic_energy` | `kinetic_energy(self)` | Sum of body energies. |

`tick()` applies callable force models, gravity and drag, integrates velocity then position, handles angular integration, clears per-tick force/torque, detects/resolves contacts, refreshes lifecycle events, applies bounds and increments `time`. `step()` clears per-call `events`/`sensor_events` before accumulating and stepping. A ray starting inside a body hits at distance 0 with zero normal. World exposes neither a public body-removal method nor a whole-world reset method; reconstruct the world to reset every body.

```python
world = ph.World(gravity=(0, -9.81))
ball = world.add("ball", ph.Circle(position=(0, 2), radius=0.25))
steps = world.step(1.0 / 60.0)
```

## Core binding

`EntityBinding(body,entity,scale=1,origin=(0,0))` requires `entity.space == "px"`, validates positive scale and synchronizes in its constructor. `.sync()` writes `entity.x = origin_x + body.x*scale`, `entity.y = origin_y - body.y*scale`, and sets `entity.vx=entity.vy=0`. This is one-way; it does not write angle, dimensions or Physics input from Core. Physics y-up to Core y-down conversion is explicit.

## Limitations

This is a small educational solver, not a full rigid-body engine. Collision checks are discrete and pairwise; fast bodies may tunnel. Stacks may jitter; bounds response is basic. It does not promise continuous collision detection, broad-phase scalability, stable complex stacking or precision-grade physical results. Keep model units consistent and describe simplifications.
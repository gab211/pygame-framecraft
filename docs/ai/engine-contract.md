# frameCraft Engine Contract for AI Generation

This document is a normative prompt component. Generate only code and configurations supported below by the current public implementation. The five source modules (`frameCraft.py`, `frameCraftGFX.py`, `frameCraftUI.py`, `frameCraftPhysics.py`, and `frameCraftSim.py`) are authoritative. Do not infer extra APIs from examples or older documentation. Unknown SimSpec keys and unsupported action types are errors, not extension points.

## Runtime and Core (`frameCraft`)

Import the public modules explicitly, e.g. `import frameCraft as fc`, `import frameCraftGFX as gfx`, `import frameCraftUI as ui`, `import frameCraftPhysics as ph`, and `import frameCraftSim as sim`. Core/GFX/UI require a pygame-compatible host; Physics itself has no Pygame dependency. Configure with `fc.GAME(title, window=(800,600), fps=60, tile=32, background=(16,16,16), debug=False)` and select a scene using `fc.SCENE(name, **vars)`. Register construction with `@fc.SCENE_BUILD(name)` on `build(ctx)`. A build function creates the scene's entities, controls and UI; runtime state belongs in `ctx.vars` or entity `data`.

Core lifecycle is `FC_BOOT(scene_name=None)`, then host-driven `FC_STEP(events, dt)` and `FC_DRAW(screen)` each frame. `FC_RESET(scene_name=None)` rebuilds and `FC_STOP()` stops. Core calls timers, entity pixel-velocity integration, rules and Core collision callbacks during each step; drawing clears the screen, renders entities, then GFX effects, virtual buttons and UI. In standalone CPython/Pygame, `fc.START(scene_name=None)` (alias of `START_STANDALONE`) initializes Pygame and owns the loop. A CodeRoom/hosted program MUST NOT call `START`: the host owns event collection, display and loop and invokes the hooks. Desktop support for a Pygame feature does not imply CodeRoom/Skulpt support; use the conservative Python-2-compatible subset and do not assume arbitrary Pygame APIs or asset access work in the host.

`fc.ENTITY(name, pos=(0,0), tag="", space="px")` creates an entity. Its public mutable fields are `name`, `tag`, `x`, `y`, `vx`, `vy`, `w`, `h`, `alive`, `solid`, `trigger`, `sprite`, `sprite_center`, `space`, `grid_cd`, `grid_t`, and `data` (a dictionary). Pixel coordinates use top-left screen origin, x right/y down; for `space="tile"`, x/y are tile indices and display/collision center is `(x*tile+tile/2, y*tile+tile/2)`. Entity width/height are pixels. `fc.RECT(name,w,h,solid=False,trigger=False)` sets dimensions/flags; `fc.TILE_RECT(name,w_tiles,h_tiles,solid=False,trigger=False)` scales dimensions by tile size. `fc.VEL(name,vx,vy)` sets pixel-space velocity in units/second; only `space="px"` entities are integrated by Core. `fc.SPRITE(name,image,center=True)` assigns a loaded image to an existing entity. `ctx.E(name)` looks up an entity; `ctx.all_tag(tag)` returns living tagged entities. Entities can be changed through their fields; do not assume unsupported fields such as `angle` exist on Core entities.

Register input with `fc.BIND(action, keys)` where keys is a name or list/tuple of names. In a rule, `ctx.down(action)` means held and `ctx.pressed(action)` means newly pressed this frame. `fc.VBUTTON(name,action,rect,label="",visible=True,style=None)` uses pixel rect `(x,y,w,h)`; a rectangle computed by `frameCraftUI` layout helpers can be passed directly. `fc.VBUTTON_SHOW(name,visible=True)` changes visibility; hidden buttons do not draw or accept pointer input but do not suppress a keyboard binding. `fc.VBUTTON_ENABLE(name,enabled=True)` independently enables/disables the button; a disabled button suppresses its shared action from both pointer and keyboard sources. Both setters return the matching button or `None`. Build buttons during scene construction so reset recreates rather than accumulates registrations. Button style recognizes `bg`, `border`, `fg` (or `color`), `border_w`, and `font`; disabled styling is caller-managed.

`fc.RULE(handler)` registers a callable `fn(ctx)` or an already `fc.REGISTER(name,fn)`-registered name. `fc.EVERY(seconds,handler)` registers a repeating `fn(ctx)` timer. `fc.ON_COLLIDE(tagA,tagB,handler)` registers a handler called as `fn(ctx,a,b)` for every overlapping tagged pair on every frame of overlap; it is not a begin-only event. Scene changes and reset should be done through public `fc.RESET(scene_name=None)`/`fc.STOP()` and scene construction; do not mutate private engine globals. `fc.ZONE(name,rect,tag="",trigger=True)` defines a pixel rectangle; `ctx.in_zone(entity_name,zone_name)` tests the entity center. `fc.BOARD(name,w,h,default=0)`, `fc.BOARD_GET(name,x,y,default=None)`, `fc.BOARD_SET(name,x,y,value)`, and `fc.BOARD_FILL(name,value)` provide grid storage. `fc.GRID_COOLDOWN(name,seconds)` and `fc.GRID_STEP(name,dx,dy)` support cooldown-limited grid movement. `fc.RESET(...)` and `fc.STOP()` are public aliases.

Core overlap is an axis-aligned bounding-box test of entity `w`/`h` in pixel coordinates. It is an overlap notification only: `solid` does not produce force, separation or bounce, and rotation is not considered. `ctx.bounce(a,b)` and `ctx.bounce_walls(e,top=True,left=True,right=True,bottom=False)` are simple game helpers, not a rigid-body solver. For physical contact resolution use `frameCraftPhysics` instead.

## Graphics and effects (`frameCraftGFX`)

GFX parts are dictionaries attached to an entity by `gfx.set_gfx(entity, parts)` or appended with `gfx.add_gfx(entity, part)`. Constructors and exact signatures are:

```python
gfx.P_RECT(x, y, w, h, fill=(255,255,255), outline=None, width=1, z=0, anchor="center")
gfx.P_CIRCLE(x, y, r, fill=(255,255,255), outline=None, width=1, z=0, anchor="center")
gfx.P_POLY(points, fill=(255,255,255), outline=None, width=1, z=0, anchor="center")
gfx.P_LINE(x1, y1, x2, y2, color=(255,255,255), width=2, z=0, anchor="center")
gfx.P_TEXT(x, y, text, size=18, color=(255,255,255), z=0, anchor="center")
```

All geometry is in screen pixels and uses screen y-down orientation. A part's `x`,`y`, line endpoints or polygon points are offsets added to its selected base. `anchor="center"` (default) bases offsets at the entity's pixel center; `anchor="topleft"` bases them at `(center_x-w/2, center_y-h/2)` using entity dimensions. These are the only implemented GFX anchor values. Rectangle `x,y` are its top-left after applying the base; they are not its center. Therefore a centered rectangle of size `w,h` normally uses `P_RECT(-w/2.0,-h/2.0,w,h,...)`. Polygon points and line endpoints are local offsets, not absolute screen positions. `P_CIRCLE` x/y are circle center offsets. Entity pixel position is treated as center; tile entities use the tile center conversion. Physics world coordinates are not automatically converted by GFX; explicitly transform them or use `EntityBinding`.

Parts draw in ascending `z`, so larger z is in front within one entity. Entities draw in insertion order; later entity rendering can cover earlier entities. Effects draw over all entities, virtual buttons over effects, and UI over buttons. Avoid separate, overlapping entity artwork for pieces intended to be a single layered graphic. For moving artwork, update the entity position and/or replace/edit its `entity.data["gfx"]` parts each frame (for example via `gfx.set_gfx`); GFX does not infer a body angle or automatically rotate parts. Recompute world-space polygon vertices when illustrating a rotating Physics body, then convert them to local offsets or draw in a consistent screen-space scheme. Do not use absolute coordinates as local offsets or double-apply entity position.

Colors are RGB integer-like triples; RGBA-like input is reduced to RGB by GFX. `gfx.draw_entity(screen,ctx,entity)` draws attached parts. `gfx.effect(name, position=(0,0), intensity=1.0, size=1.0, duration=1.0, direction=0, colors=None)` emits a visual-only burst; pixel position and degree direction are screen-space. Built-in profile names are exactly `explosion`, `fire`, `smoke`, `sparks`, `electric`, `dust`, `debris`, `shockwave`, and `confetti`. `gfx.register_effect(name,profile)` accepts profile keys `count,speed,life,size,grow,gravity,drag,shape,colors,spread`; particle shapes are `circle` (default), `line`, `rect`, and `ring`. `gfx.emitter(name,position=(0,0),rate=12,**options)` returns an emitter with `set_position(position)` and `stop()`. `gfx.update_effects(dt,frame=None)`, `gfx.draw_effects(screen)`, and `gfx.reset_effects()` manage the bounded effect system (500 particles, 32 emitters). Particles are visual only: they are not Physics bodies, do not fade by alpha, and must not be presented as measured physical outcomes.

## Text UI (`frameCraftUI`)

The supported component is text. Exact constructor:

```python
ui.UI_TEXT(name, x, y, text="", anchor="topleft", z=0, space="screen", entity=None,
          bind=None, fmt=None, font=None, size=18, color=(255,255,255),
          bg=None, border=None, border_w=1, pad=4, alpha=255, visible=True)
```

`space` is `"screen"` or `"entity"`; screen x/y are pixel coordinates and entity-space x/y are offsets from the named entity center. Anchors are `topleft`, `top`, `topright`, `left`, `center`, `right`, `bottomleft`, `bottom`, `bottomright`. Text is static unless bound. `bind` may be a `ctx.vars` key string, callable receiving `ctx`, `("var",key)`, or `("entity",name,attribute)`. `fmt` may be `None`, a string containing `{v}`, or callable receiving the bound value. This supports dynamic measurements when a rule writes fresh values into `ctx.vars`; the UI itself does not calculate physics or mutate model state. Optional background/border, padding, size, RGB color and text alpha style the display. `ui.UI_HIDE(name,visible=False)` changes visibility; `ui.UI_RESET()` clears the registry; `ui.UI_DRAW(screen,ctx)` renders it. Core automatically resets UI during scene rebuild and draws it last. Virtual buttons are Core controls, not UI text widgets; pair button actions with `ctx.pressed` and publish resulting state/measurements into `ctx.vars` for UI bindings. No graphs, sliders or numeric widgets are implemented by this module.

## Physics (`frameCraftPhysics`)

Physics is independent of Core rendering and uses x-right/y-up world coordinates. SI units are recommended (m, s, kg, N, N·m); the engine does not enforce a unit system. Angles and angular velocity are degrees and degrees/second. `World(gravity=(0,-9.81), fixed_dt=1.0/120, max_steps=8, bounds=None, max_bodies=128)` owns bodies, force models, contacts and events. `step(dt,on_tick=None)` accumulates seconds, executes bounded fixed steps and returns steps executed; excess accumulated time is capped and recorded in `dropped_time`. `tick()` advances exactly one semi-implicit Euler fixed step. Resource validation limits `max_steps` to 1..32 and `max_bodies` to 1..256. `world.add(name,body)` registers unique names; `world.by_name`, `world.bodies`, and `world.add_force(model)` are public.

`Body(position=(0,0), velocity=(0,0), mass=1, radius=0.5, size=None, static=False, restitution=0.8, friction=0.0, drag=0.0, gravity_scale=1.0, collision=True, angle=0, sensor=False, angular_velocity=0, fixed_rotation=True, angular_damping=0, inertia=None)` constructs a circle when `size is None`, otherwise a box. Convenience signatures: `Circle(radius=0.5, **kwargs)`, `Box(size=(1,1), angle=0, **kwargs)`, `Polygon(vertices, angle=0, **kwargs)`. Polygon vertices are local convex, non-degenerate points; concave polygons are rejected. Mass, radius, dimensions and explicit inertia must be positive. Restitution is in [0,1]; friction, drag and angular damping are nonnegative. Static bodies have zero inverse mass and do not move. `collision=False` excludes the body from collision/raycast. Sensors detect overlaps without physical resolution. Circle angle is unsupported.

`World.tick` applies gravity scaled by `gravity_scale`, accumulated forces, linear drag (`drag*velocity`), then integrates velocity/position. `body.apply_force(force,point=None)` adds force for the next fixed step only; persistent effects belong in a force model called each tick. An optional world-space point generates torque. `body.apply_impulse(impulse,point=None)` changes linear velocity immediately and may change angular velocity for an off-center point. `body.apply_torque(torque)` accumulates torque for the next tick. `body.set_position`, `set_velocity`, `set_angle`, `set_angular_velocity`, `speed()`, `momentum()`, and `kinetic_energy()` are available. Rotation is enabled only with `fixed_rotation=False`; default inertia is solid disk `0.5*m*r²` for circles and rectangular `m*(w²+h²)/12` for boxes, and a positive `inertia` overrides it. Polygon inertia is calculated from its vertices.

Collision detection is discrete, pairwise narrow-phase for circles, axis-aligned/rotated boxes and convex polygons. `contact(a,b)` returns `(normal_x,normal_y,penetration)` or `None`; normal points from a toward b. Physical non-sensor contacts are position-corrected and resolved with restitution and friction impulses, including angular response. `ContactInfo` fields are `body_a`, `body_b`, `point`, `normal`, `penetration`, `approach_speed`, `normal_impulse`. `world.contact_info` contains the current tick's snapshots; `world.contacts` contains name pairs. `world.events` queues `{type,contact}` lifecycle records with `type` `begin`, `stay`, or `end`; `world.sensor_events` similarly carries `{type,sensor}` where sensor info has `body_a`,`body_b`. `step()` refreshes event queues for its latest update; consume/copy data promptly. `reset_events()` clears active lifecycle state and queues.

`world.raycast(origin,direction,max_distance,exclude=None,include_sensors=False)` returns the nearest hit dictionary (`body`, `point`, `distance`, `normal`) or `None`; direction is normalized internally and must be nonzero. A ray beginning inside a body hits at distance zero with zero normal. `Spring(a,b,stiffness,rest_length,damping=0)` is callable as a force model; `PairGravity(G=6.67430e-11,softening=0.01)` is softened mutual Newtonian attraction with model-chosen units. `EntityBinding(body,entity,scale=1,origin=(0,0))` is one-way body-to-pixel-entity synchronization and requires `entity.space == "px"`; it maps x to `origin.x+x*scale` and y to `origin.y-y*scale`, without writing an entity angle. Core does not rotate drawings automatically.

This is a small educational solver, not a full rigid-body engine: detection is discrete (fast bodies may tunnel), pair checks and contact resolution are simple, stacks may jitter, and bounds handling is basic. Do not claim continuous collision detection, stable complex stacking, or precision-grade results. Core AABB callbacks and Physics collision resolution are separate systems and do not synchronize automatically.

## Simulation and SimSpec (`frameCraftSim`)

`SCHEMA_VERSION == "0.1"`. `Simulation(spec)` accepts a JSON-compatible dictionary; `validate(spec)` returns `True` or raises; `load_json(text)` additionally requires host `json` support. Required top-level keys are `schemaVersion` equal to `"0.1"` and `objects` (list). Dictionaries are closed: keys outside the lists below MUST NOT be generated. Identifiers are nonempty strings without `.` and not starting with `$`.

Supported complete structure (optional keys are shown as optional):

```text
root = {schemaVersion, objects, title?, world?, view?, parameters?, variables?, seed?,
        randomSources?, forces?, controls?, actions?, events?, measurements?, tasks?, presets?, paused?}
world = {gravity?, fixed_dt?, max_steps?, bounds?, max_bodies?}
view = {window?, scale?, origin?, background?, fps?}
parameter = {default, min, max, step?, label?, unit?}
variable = {default}
object = {id, type, position?, velocity?, mass?, radius?, size?, vertices?, angle?, static?,
          restitution?, friction?, drag?, gravity_scale?, collision?, sensor?, color?,
          angular_velocity?, fixed_rotation?, angular_damping?, inertia?}
force = {type:"spring", a, b, stiffness, rest_length, damping?}
      | {type:"pairGravity", G?, softening?}
      | {type:"constant", target, force}
control = {label, action, keys?}
randomSource = {values, weights?}
action operation keys = {type, target?, value?, parameter?, speed?, angle?, variable?, amount?,
                         effect?, position?, intensity?, size?, duration?, direction?, colors?, source?}
event = {on, phase?, body?, other?, min_impulse?, min_approach_speed?, after?, interval?, actions?}
measurement = {id, source, unit?}
preset = {id, parameters}
```

Object `type` is exactly `circle`, `box`, or `polygon`; geometry-specific combinations must satisfy the Physics constructors (circle has no `size`/`vertices`; box has no `radius`/`vertices`; polygon requires `vertices` and may not specify `size`/`radius`). Colors are RGB integer triples from 0 to 255. Parameter values are numeric within `min..max`; step is positive. `$parameters.NAME` references a parameter value in resolved object/world/force data. Variables have numeric defaults. `randomSources` values is a nonempty list and optional weights must match length, be nonnegative and have positive sum. `seed` initializes a private RNG; CPython uses `random.Random`, while hosts without it use an internal Park–Miller fallback. Explicit seeds are reproducible and reset replays the simulation's stream; independent simulations have independent RNG state. The two RNG implementations need not produce identical sequences. `paused` defaults to true. `tasks` is accepted at root but has no runtime behavior; do not treat it as executable or supported task machinery.

Forces support only `spring`, `pairGravity`, and `constant`. Action `type` strings are exactly `reset`, `pause`, `resume`, `toggle`, `step`, `setVelocity`, `setPolarVelocity`, `impulse`, `increase`, `decrease`, `setVariable`, `addVariable`, `effect`, and `sampleRandom`. Action maps names to lists of at most 32 operations. `setVelocity`/`impulse` require existing `target` and vector `value`; `setPolarVelocity` needs target, nonnegative speed and degree angle; increase/decrease adjust a defined parameter by its configured step (the operation's `amount` is not used); variable actions require declared variable and `value` or `amount`; sampleRandom requires source and variable. `effect` only accepts the nine built-in GFX profiles and routes through a pixel-mapping visual handler when installed; without one, the action is skipped. SimSpec installation updates local GFX polygon points from current Physics vertices so rotating boxes and polygons render without an entity angle attribute.

Events support `on="collision"`, `"sensor"`, or `"timer"`. Collision/sensor phase is `begin`, `stay`, or `end` (default begin); optional body/other filter existing IDs or `"auto"`. Collision thresholds `min_impulse` and `min_approach_speed` are nonnegative and apply to physical collision events. Timer requires nonnegative `after`, and optional positive `interval`. Event `actions` use the same operation syntax and limit. Controls reference declared action names and have `label`, `action`, optional `keys`; install creates a keyboard binding and virtual button. At most 12 controls are supported.

Measurements require unique `id` (not `time`) and `source`. Supported sources are `world.kinetic_energy` or `BODY_ID.FIELD`, where field is exactly `x,y,vx,vy,ax,ay,mass,speed,kinetic_energy,momentum_x,momentum_y`. `unit` is metadata. `measure()` always provides `time` and simulation variables plus configured values. `Statistics` supports `reset`, `add`, `count_value`, `result`, and `histogram(edges)`; `Simulation.observe(name,value)`, `count_result(name,value)`, and `statistic(name)` expose it. Numeric results include count, sum, min, max, mean, population variance, standard deviation, frequencies and relative frequencies. Histogram edges strictly increase; bins are left-inclusive/right-exclusive except the final right edge is included. `random_float(low=0.0,high=1.0)`, inclusive `random_int(low,high)`, and `choose(values,weights=None)` use the simulation's seeded RNG.

`Simulation.reset()` rebuilds the Physics world, resets RNG to configured seed, variables, statistics, timers, event state and measurement history, and restores paused state. `set_parameter(name,value)` stages a bounded value; rebuild/reset is required for bindings to be reapplied. `preset(name)` applies preset parameter values and resets. `update(dt)` advances only when unpaused and syncs bindings; `single_step()` advances one fixed tick and remains paused. `collision_events()`, `sensor_events()`, `raycast(...)`, `action(name)`, `measure()`, and `set_effect_handler(handler)` are available. `install(scene="simulation")` configures Core/GFX/UI, creates a Core entity per Physics body, maps the world view, and registers controls and a Core rule; call `fc.START()` only for standalone desktop execution, not under a host loop. Rendering is not physics: visual-only decorations must be labeled as such. Extend declarative models with ordinary Python around public Simulation/Physics/Core hooks when necessary; do not add undeclared SimSpec keys or pretend arbitrary Python callbacks are declarative fields.

## Minimal valid patterns

Hosted Core-compatible game skeleton (the host starts the scene):

```python
import frameCraft as fc
import frameCraftGFX as gfx
import frameCraftUI as ui

fc.GAME("Example", window=(640, 400), fps=60)
fc.SCENE("main")

@fc.SCENE_BUILD("main")
def build(ctx):
    player = fc.ENTITY("player", (100, 200), tag="player")
    fc.RECT(player.name, 24, 24)
    gfx.set_gfx(player, [gfx.P_RECT(-12, -12, 24, 24, fill=(60,180,240))])
    fc.BIND("right", "right")
    ui.UI_TEXT("status", 8, 8, bind="status")
    def update(ctx):
        ctx.vars["status"] = "Moving" if ctx.down("right") else "Ready"
    fc.RULE(update)
```

Minimal SimSpec 0.1 (physics world uses y-up coordinates):

```python
spec = {
    "schemaVersion": "0.1",
    "objects": [{"id": "ball", "type": "circle", "radius": 0.2,
                 "position": [0, 1], "velocity": [1, 0], "mass": 1}],
    "world": {"gravity": [0, -9.81]},
    "measurements": [{"id": "speed", "source": "ball.speed", "unit": "m/s"}]
}
simulation = frameCraftSim.Simulation(spec)
```
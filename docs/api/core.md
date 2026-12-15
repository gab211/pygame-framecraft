# Core API (`frameCraft`)

Public module API summarized from `src/frameCraft.py`. Core and its drawing path require a Pygame-compatible module. Coordinates are pixels unless an entity has `space='tile'`; screen y increases downward. `dt`/timer values are seconds.

## Configuration, scenes and runtime

| API | Signature | Behavior |
|---|---|---|
| `GAME` | `GAME(title, window=(800,600), fps=60, tile=32, background=(0,0,0))` | Configure global game context; window is pixels. |
| `SCENE` | `SCENE(name)` | Select/register scene name. |
| `SCENE_BUILD` | `SCENE_BUILD(name)` | Decorator registering `build(ctx)` called on scene construction. |
| `SCENE_CHANGE` | `SCENE_CHANGE(name)` | Request scene transition. |
| `FC_BOOT` | `FC_BOOT(scene_name=None)` | Initialize/start context and build selected/default scene. |
| `FC_STEP` | `FC_STEP(events, dt)` | Process host events and advance one frame; `dt` seconds. |
| `FC_DRAW` | `FC_DRAW(screen)` | Render to supplied Pygame-compatible surface. |
| `FC_RESET` | `FC_RESET(scene_name=None)` | Reset runtime and rebuild chosen scene. |
| `FC_STOP` | `FC_STOP()` | Mark context stopped. |
| `START_STANDALONE` | `START_STANDALONE(scene_name=None)` | Initialize Pygame and own the event/update/draw loop. |
| `START` | `START(scene_name=None)` | Alias for standalone runner. |
| `RESET`, `STOP` | `RESET(scene_name=None)`, `STOP()` | Public convenience aliases. |

Standalone startup requires Pygame. Hosted programs use BOOT/STEP/DRAW and must not invoke START. Context tracks configuration, entities, callbacks, input, timers, variables and runtime state; `ctx.vars` is the mutable user data dictionary. `ctx.dt`, `ctx.pressed(action)`, `ctx.down(action)` and entity lookup `ctx.E(name)` are used by callbacks.

## Entities and scene declarations

`ENTITY(name, pos=(0,0), tag='', space='px')` creates/returns an entity (`space` is `px` or tile-oriented). Entities expose `name`, `tag`, `x`, `y`, `vx`, `vy`, `w`, `h`, `alive`, `solid`, `trigger`, `sprite`, `sprite_center`, `space`, `grid_cd`, `grid_t`, and `data`. Pixel positions and dimensions are pixels; tile positions are tile coordinates and are converted using configured tile size for display/collision.

| API | Signature | Effect |
|---|---|---|
| `RECT` | `RECT(name, w, h, solid=False, trigger=False)` | Set rectangle size/flags; returns entity or `None`. |
| `TILE_RECT` | `TILE_RECT(name, w_tiles, h_tiles, solid=False, trigger=False)` | Set tile-scaled rectangle. |
| `SPRITE` | `SPRITE(name, image, center=True)` | Load/assign image to existing entity; returns entity or `None`. |
| `VEL` | `VEL(name, vx, vy)` | Set velocity in entity coordinate units per second; returns entity/None. |
| `GRID_COOLDOWN` | `GRID_COOLDOWN(name, seconds)` | Set grid-step cooldown. |
| `GRID_STEP` | `GRID_STEP(name, dx, dy)` | Request discrete movement. |
| `ZONE` | `ZONE(name, rect, tag='', trigger=True)` | Register pixel rectangle zone. |

Scene builders may create entities and define graphics/UI. The actual entity layout and supported definitions are the functions above; Physics bodies are not Core entities unless explicitly bridged.

## Input, callbacks and data

`BIND(action, keys)` binds one key or a sequence of keys to an action (key names normalized to lowercase). `VBUTTON(name, action, rect, label='', visible=True, style=None)` creates a pixel-space virtual button; `VBUTTON_SHOW(name, visible=True)` changes visibility. `REGISTER(name, fn)` registers a named callback. `RULE(handler)` appends a callable or registered name as a per-frame rule. `EVERY(seconds, handler)` registers a repeating timer. `ON_COLLIDE(tagA, tagB, handler)` registers a tag-pair callback. These mutate the active context and return the registration/object where implemented.

Callbacks generally receive `ctx`; timers and collision handlers follow the registered callback dispatch in the runtime. `ctx.vars` persists user values for UI bindings. `BOARD(name,w,h,default=0)`, `BOARD_GET(name,x,y,default=None)`, `BOARD_SET(name,x,y,value)`, and `BOARD_FILL(name,value)` manage named grid boards. Bounds/unknown-board access may return the supplied default or no value.

## Collision distinction

Core collision/zone handling is a simple game-oriented overlap/trigger mechanism attached to Core entities and tags. It is not a force-based, mass-aware rigid-body solver and does not provide Physics contacts, rotational dynamics, or physical raycasts. Use [frameCraftPhysics](physics.md) for those features.
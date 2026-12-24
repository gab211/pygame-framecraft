# Core API (`frameCraft`)

Core owns the scene context, input, callbacks, entities, camera and the frame/render orchestration. It imports Pygame optionally, but drawing and `FC_BOOT` require a compatible runtime. Screen coordinates use x-right/y-down; time arguments and `dt` are seconds.

## Contents

- [Configuration and lifecycle](#configuration-and-lifecycle)
- [Scenes, state and pause](#scenes-state-and-pause)
- [Entities](#entities)
- [Input and virtual buttons](#input-and-virtual-buttons)
- [Rules, timers and scheduling](#rules-timers-and-scheduling)
- [Movement, collisions and zones](#movement-collisions-and-zones)
- [Camera](#camera)
- [Animation and behaviors](#animation-and-behaviors)
- [Boards and tilemaps](#boards-and-tilemaps)
- [Tile collision and platformer](#tile-collision-and-platformer)
- [Navigation and spatial queries](#navigation-and-spatial-queries)
- [Tile interactions](#tile-interactions)
- [Backgrounds, trails and effects](#backgrounds-trails-and-effects)
- [Transitions](#transitions)
- [Audio](#audio)

## Configuration and lifecycle

| API | Signature | Return / notes |
|---|---|---|
| `GAME` | `GAME(title, window=(800,600), fps=60, tile=32, background=(16,16,16), debug=False)` | Sets context configuration. Window is pixels. |
| `SCENE` | `SCENE(name, **vars_)` | Registers/selects scene and default `ctx.vars` template. |
| `SCENE_BUILD` | `SCENE_BUILD(name)` | Decorator; builder called as `build(ctx)` when scene builds. |
| `FC_BOOT` | `FC_BOOT(scene_name=None)` | Clears globals and builds scene; requires Pygame and registered scene. |
| `FC_STEP` | `FC_STEP(events, dt)` | Host frame update. `events` is event list or `None`; `dt` seconds. |
| `FC_DRAW` | `FC_DRAW(screen)` | Renders into supplied surface; does not promise host display flip. |
| `FC_RESET` | `FC_RESET(scene_name=None)` | Rebuilds current or named scene. |
| `GOTO` | `GOTO(name)` | Builds registered scene; returns `True`, unknown scene raises `ValueError`. |
| `CURRENT_SCENE` | `CURRENT_SCENE()` | Current scene name. |
| `FC_STOP` | `FC_STOP()` | Stops sounds and marks runtime stopped. |
| `RESET` / `STOP` | `RESET(scene_name=None)`, `STOP()` | Public aliases for reset/stop. |
| `START_STANDALONE` / `START` | `START_STANDALONE(scene_name=None)`, `START(scene_name=None)` | Starts standalone Pygame loop; do not call from host-driven runtime. |
| `ASSET_RESOLVER` | `ASSET_RESOLVER(fn)` | Sets optional callable `fn(spec)`; resolver exceptions fall back to original spec. |

## Scenes, state and pause

`FC_RESET` rebuilds scene-owned runtime collections: entities, tags, rules, collisions, timers, scheduled actions, boards, virtual buttons, input state and trails. UI and GFX effects reset through optional module hooks; audio stops. The game configuration persists. `ctx.vars` is cloned from the last `SCENE(..., **vars_)` template. `ctx.globals` is module-runtime state: `FC_BOOT` clears it, ordinary `GOTO` does not.

| API | Signature | Return / notes |
|---|---|---|
| `PAUSE` | `PAUSE()` | Sets paused; returns `True`. |
| `RESUME` | `RESUME()` | Clears paused; returns `False`. |
| `TOGGLE_PAUSE` | `TOGGLE_PAUSE()` | Toggles and returns new state. |
| `IS_PAUSED` | `IS_PAUSED()` | Boolean. |
| `SET_GLOBAL` | `SET_GLOBAL(name, value)` | Requires nonempty string; returns value. |
| `GET_GLOBAL` | `GET_GLOBAL(name, default=None)` | Value or default. |
| `CLEAR_GLOBALS` | `CLEAR_GLOBALS()` | Clears all globals. |

Store scene-local application state in `ctx.vars`; use globals only for intentional cross-scene state.

## Entities

`ENTITY(name, pos=(0,0), tag="", space="px")` creates/returns an `Entity`. Fields: `name,tag,x,y,vx,vy,w,h,alive,solid,trigger,sprite,sprite_center,space,grid_cd,grid_t,data`. `data` is a user dict; GFX stores parts at `data["gfx"]`. Core does not provide `angle` on Entity.

| API | Signature | Return / notes |
|---|---|---|
| `SPRITE` | `SPRITE(name, image, center=True)` | Assigns image to existing entity; unavailable/load failure may produce no sprite. |
| `RECT` | `RECT(name, w, h, solid=False, trigger=False)` | Sets pixel dimensions and flags. |
| `TILE_RECT` | `TILE_RECT(name, w_tiles, h_tiles, solid=False, trigger=False)` | Tile-scaled dimensions. |
| `VEL` | `VEL(name, vx, vy)` | Sets px velocity in pixels/second; tile-space velocity is not Core-integrated. |
| `EXISTS` | `EXISTS(name)` | Boolean. |
| `SHOW` / `VISIBLE` | `SHOW(name, visible=True)`, `VISIBLE(name)` | Set/query visibility; visibility does not mean disabled. |
| `ENABLE` / `ENABLED` | `ENABLE(name, enabled=True)`, `ENABLED(name)` | Set/query enabled state. |
| `DESTROY` | `DESTROY(name)` | Marks dead and removes from entity/tag registries. |

Core px `x/y` denotes entity center; `w/h` are pixels. `space="tile"` stores grid coordinates. `ctx.E(name)` returns entity/`None`; `ctx.all_tag(tag)` returns living tagged entities (set-backed order not guaranteed).

## Input and virtual buttons

`BIND(action, keys)` accepts a key name or list/tuple. `ctx.down(action)` reports held state; `ctx.pressed(action)` reports a rising edge for the current update.

| API | Signature | Return / notes |
|---|---|---|
| `VBUTTON` | `VBUTTON(name, action, rect, label="", visible=True, style=None)` | Registers pixel rect `(x,y,w,h)`; button object. |
| `VBUTTON_SHOW` | `VBUTTON_SHOW(name, visible=True)` | Button or `None`; controls drawing and pointer input. |
| `VBUTTON_ENABLE` | `VBUTTON_ENABLE(name, enabled=True)` | Button or `None`; disabled suppresses shared action from pointer and keyboard. |

Hidden is not disabled: hidden buttons do not accept pointer input but do not suppress a keyboard binding. Button styling is caller-supplied; no automatic disabled appearance.

## Rules, timers and scheduling

Callbacks run synchronously in the frame loop. `RULE` and timer callbacks receive the context as their only argument. Collision callbacks receive `(ctx,a,b)`.

| API | Signature | Return / notes |
|---|---|---|
| `REGISTER` | `REGISTER(name, fn)` | Registers named callable. |
| `RULE` | `RULE(handler)` | Registers `fn(ctx)` per normal frame. |
| `PAUSE_RULE` | `PAUSE_RULE(handler)` | Registers `fn(ctx)` during paused frames. |
| `EVERY` | `EVERY(seconds, handler)` | Repeating timer; callback `fn(ctx)`. |
| `AFTER` | `AFTER(seconds, handler)` | One-shot scheduled callback; returns handle. |
| `CANCEL` | `CANCEL(handle)` | Boolean cancellation result. |
| `IS_SCHEDULED` | `IS_SCHEDULED(handle)` | Boolean. |
| `SEQUENCE` | `SEQUENCE(steps, repeat=False, duration=None)` | Handle; `steps` is nonempty list/tuple of `(time_seconds, callable)`; sorted by time. Repeating duration must be positive. |

Avoid blocking callbacks; elapsed-time logic belongs in `ctx.dt`, timers or `SEQUENCE`.

## Movement, collisions and zones

| API | Signature | Return / notes |
|---|---|---|
| `GRID_COOLDOWN` | `GRID_COOLDOWN(name, seconds)` | Sets positive/usable cooldown in seconds. |
| `GRID_STEP` | `GRID_STEP(name, dx, dy)` | Cooldown-limited grid step. |
| `ON_COLLIDE` | `ON_COLLIDE(tagA, tagB, handler)` | Handler `fn(ctx,a,b)` on each overlapping frame. |
| `ZONE` | `ZONE(name, rect, tag="", trigger=True)` | Registers pixel rectangle. |
| `ctx.in_zone` | `in_zone(self, ent_name, zone_name)` | Tests entity center; bool. |
| `ctx.bounce` | `bounce(self, a, b)` | Inverts one velocity component based on dominant center separation. |
| `ctx.bounce_walls` | `bounce_walls(self, e, top=True, left=True, right=True, bottom=False)` | Pixel-only clamp/bounce against configured window bounds. |

Core collision is AABB overlap, no rotation or impulse resolution. `solid` does not make an entity physically solid. Use `frameCraftPhysics` for physical contacts.

## Camera

`CAMERA(x=None,y=None,zoom=None)`, `CAMERA_MOVE(dx,dy)`, `CAMERA_FOLLOW(name,smooth=0.0,deadzone=(0,0),offset=(0,0),axis="both")`, `CAMERA_UNFOLLOW()`, `CAMERA_ZOOM(zoom)`, `CAMERA_SHAKE(strength=8.0,duration=0.3)`, `CAMERA_ZOOM_TO(zoom,duration=0.5)`, `CAMERA_STOP_EFFECTS()`, `CAMERA_BOUNDS(x,y,width,height)`, `CAMERA_CLEAR_BOUNDS()`, `CAMERA_RESET()`, `CAMERA_POSITION()`, `WORLD_TO_SCREEN(x,y)`, `SCREEN_TO_WORLD(x,y)`. Follow axis: `both`, `x`, `y`; smooth/duration use seconds. Camera coordinates are Core pixels. Camera transformations apply to world-space entities/graphics, not UI screen-space text.

## Animation and behaviors

`ANIMATE(name,prop,target,duration,easing="linear",repeat=False,pingpong=False)`, `STOP_ANIMATION(name,prop=None)`, `IS_ANIMATING(name,prop=None)`. Duration is seconds. Easing values: `linear`, `ease_in`, `ease_out`, `ease_in_out`, `sine`, `bounce`.

`ANIMATE_GFX(name,frames,fps=8.0,repeat=True,pingpong=False)` and `ANIMATE_SPRITE(name,frames,fps=8.0,repeat=True,pingpong=False,center=True)` use frame sequences; `STOP_FRAMES(name)`, `IS_PLAYING(name)`. fps is frames/second. GFX frames are part collections; sprite frames are image specs.

Movement helpers: `CHASE(name,target,speed=100.0,radius=None,stop_distance=0.0,board=None)`, `FLEE(name,target,speed=100.0,radius=200.0,board=None)`, `WANDER(name,speed=60.0,radius=150.0,wait=(0.3,1.5),seed=0,board=None)`, `MOVE_TO(name,x,y,speed=100.0,tolerance=1.0)`, `PATROL(name,points,speed=100.0,pingpong=False,wait=0.0,tolerance=1.0)`, `STOP_BEHAVIOR(name)`, `BEHAVIOR(name)`. Speeds are pixels/second, waits seconds. `BEHAVIOR(name)` returns behavior kind string or `None` for absent entity/behavior.

## Boards and tilemaps

`BOARD(name,w,h,default=0)`, `BOARD_GET(name,x,y,default=None)`, `BOARD_SET(name,x,y,value)`, `BOARD_FILL(name,value)`. `TILEMAP(name,rows)` creates a named grid from row strings. `TILE_DEFINE(name,symbol,solid=False,kind="floor",one_way=False)`, `TILESET(name,style="classic")`, `TILEMAP_SHOW(name,visible=True)`, `TILE_GET(name,x,y,default=None)`, `TILE_SET(name,x,y,symbol)`. Tileset styles: `classic`, `dungeon`, `nature`, `industrial`, `space`.

`TILE_SIZE(name)` returns `(width,height)` or `None`; `TILE_FIND(name,symbol)` returns row-major list of `(x,y)` matches or `[]`. `TILE_SOLID(name,x,y)` returns true for out-of-bounds/missing board; `TILE_WALKABLE(name,x,y)` returns false for out-of-bounds. `TILE_TO_WORLD(x,y)` and `WORLD_TO_TILE(x,y)` convert using `GAME` tile size.

## Tile collision and platformer

`TILE_COLLISION(name,board=None)` configures an entity against a tile board. `PLATFORMER(name,board,speed=220.0,gravity=900.0,jump=420.0,max_fall=900.0,climb=150.0,coyote=0.1,buffer=0.12,controls=True,actions=None)` configures platform movement; `JUMP(name)`, `GROUNDED(name)`, `ON_LADDER(name)`, `PLATFORMER_STOP(name)`, `TOUCHING_WALL(name,side=None)`, `TOUCHING_CEILING(name)` access/control status. Speeds are px/s; coyote and buffer are seconds. Positive screen y is down.

## Navigation and spatial queries

| API | Signature | Result |
|---|---|---|
| `NEIGHBORS` | `NEIGHBORS(board,x,y,diagonal=False,blocked=None)` | List of neighboring `(x,y)` cells; `[]` for invalid board. |
| `FIND_PATH` | `FIND_PATH(board,start,goal,diagonal=False,blocked=None)` | Path list including start/goal, or `[]`. |
| `FOLLOW_PATH` | `FOLLOW_PATH(name,path,speed=100.0)` | Success bool. |
| `NAVIGATE` | `NAVIGATE(name,board,goal,speed=100.0,diagonal=False,blocked=None,repath=True)` | Success bool. |
| `NAVIGATION_STATUS` | `NAVIGATION_STATUS(name)` | Status string (including `moving`) or `None`. |
| `TILE_RAYCAST` | `TILE_RAYCAST(board,start,direction,max_distance=100.0,blocked=None)` | Hit record or `None`. |
| `LINE_OF_SIGHT` | `LINE_OF_SIGHT(board,start,goal,blocked=None)` | Bool. |
| `DISTANCE` | `DISTANCE(name_a,name_b)` | Distance or `None` when either entity is missing. |
| `IN_RANGE` | `IN_RANGE(name_a,name_b,radius)` | Bool. |
| `CAN_SEE` | `CAN_SEE(name_a,name_b,board=None,radius=None)` | Bool. |
| `NEARBY` | `NEARBY(name,tag,radius)` | Entity list. |
| `NEAREST` | `NEAREST(name,tag,radius=None)` | Entity or `None`. |
| `DIRECTION_TO` | `DIRECTION_TO(name_a,name_b)` | Normalized `(dx,dy)` in screen coordinates or `None` if missing/coincident. |
| `TILE_POSITION` | `TILE_POSITION(name)` | `(x,y)` tile coordinates or `None`. |
| `TILE_AHEAD` | `TILE_AHEAD(name,board,dx,dy,default=None)` | Tile symbol/value or default. |
| `CAN_MOVE` | `CAN_MOVE(name,board,dx,dy)` | Bool; validates step/walkability. |
| `TILE_MOVE` | `TILE_MOVE(name,board,dx,dy)` | Bool; moves only when enabled and cooldown allows. |
| `TILE_KIND` | `TILE_KIND(name,x,y)` | Kind string or `None`. |

Blocked-cell format is a sequence of coordinate pairs or the supported predicate form in the implementation. For exact path rules, use cardinal directions unless diagonal movement is explicitly needed.

## Tile interactions

`ON_TILE(name,board,symbol,handler)` and `ON_TILE_LEAVE(name,board,symbol,handler)` register enter/leave callbacks and return `handler`. Callback signature is `handler(ctx, entity, x, y)`; `symbol` is a one-character registration filter, not a callback argument. `COLLECT(board,x,y,replacement=".")`, `OPEN_DOOR(board,x,y)`, `CLOSE_DOOR(board,x,y)`, `TOGGLE_DOOR(board,x,y)` return success booleans and mutate board cells.

## Backgrounds, trails and effects

`BACKGROUND(name,seed=0,parallax=True)`; supported names: `space`, `mountains`, `forest`, `city`, `desert`, `ocean`. `BACKGROUND_CLEAR()` clears. Trail registry: `TRAIL(name,trail)`, `TRAIL_REMOVE(name)`, `TRAIL_SHOW(name,visible=True)`.

Core updates/draws GFX effects when GFX is available. See [GFX API](gfx.md) for particle profiles, limits and Trail methods. Effects are visual-only.

## Transitions

`TRANSITION(name,effect="curtain",duration=0.8,color=(0,0,0))`: supported effects `wipe_left`, `wipe_right`, `wipe_up`, `wipe_down`, `curtain`, `shutter`, `blinds`, `mosaic`, `iris`. Returns `False` if a transition is already running; otherwise `True`. Duration is finite nonnegative seconds; zero duration immediately changes scene. `IS_TRANSITIONING()` returns bool. `FLASH(color=(255,255,255),duration=0.08)` draws a screen overlay; zero clears it.

## Audio

Audio backend is optional; `AUDIO_AVAILABLE()` returns bool. `SOUND_NAMES()` returns sorted preset names. Forty presets: `jump,double_jump,land,step,dash,bounce,fall,teleport,coin,gem,pickup,powerup,powerdown,heal,unlock,checkpoint,laser,shoot,missile,explosion,hit,hurt,shield,zap,door_open,door_close,switch,engine,thrust,splash,break,collision,click,hover,confirm,cancel,error,warning,tick,alarm`.

| API | Signature | Return / notes |
|---|---|---|
| `SOUND` | `SOUND(name,volume=1.0,pitch=1.0,delay=0.0)` | Backend handle or `None`; volume 0–1, pitch 0.1–4. |
| `TONE` | `TONE(frequency=440.0,duration=0.2,wave="sine",volume=0.5,end_frequency=None,attack=0.005,release=0.05,delay=0.0)` | Handle or `None`; wave `sine`, `square`, `triangle`, `sawtooth`, `noise`. |
| `STOP_SOUND` | `STOP_SOUND(handle)` | Bool. |
| `STOP_ALL_SOUNDS` | `STOP_ALL_SOUNDS()` | Stops all; no explicit return. |
| `SOUND_PLAYING` | `SOUND_PLAYING(handle)` | Bool. |
| `VOLUME` | `VOLUME(value=_FC_AUDIO_UNSET)` | No argument queries; argument clamps finite value to 0–1 and returns it. Sentinel is internal; callers omit argument. |
| `MUTE` / `UNMUTE` / `IS_MUTED` | `MUTE()`, `UNMUTE()`, `IS_MUTED()` | Set mute / unmute (no explicit value); query bool. |
| `SOUND_SEQUENCE` | `SOUND_SEQUENCE(name,events,repeat=False,volume=1.0)` | Returns `name`; events 1–256 ascending `(seconds,preset[,event_volume[,pitch]])` tuples. |
| `SOUND_SEQUENCE_STOP` | `SOUND_SEQUENCE_STOP(name)` | Bool. |
| `SOUND_SEQUENCE_PAUSE` | `SOUND_SEQUENCE_PAUSE(name)` | Bool. |
| `SOUND_SEQUENCE_RESUME` | `SOUND_SEQUENCE_RESUME(name)` | Bool. |
| `SOUND_SEQUENCE_PLAYING` | `SOUND_SEQUENCE_PLAYING(name)` | Bool. |
| `SOUND_SEQUENCE_STOP_ALL` | `SOUND_SEQUENCE_STOP_ALL()` | Stops all; no explicit return. |

`SEQUENCE(steps,repeat=False,duration=None)` is the general callback scheduler described above, not an audio sequence. Unavailable audio is a normal no-op path; do not make gameplay depend on a returned handle.
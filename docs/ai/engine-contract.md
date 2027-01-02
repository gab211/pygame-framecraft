# frameCraft Engine Contract for AI Generation

Normative technical reference for generated applications. The current public implementation is authoritative. Use only APIs listed here; do not call private names (leading `_`), mutate module-private registries, or invent SimSpec keys. Core/GFX/UI require a compatible Pygame host; `frameCraftPhysics` is independent of Pygame.

## Contents

01. [Runtime and compatibility](#01-runtime-and-compatibility) · 02. [Imports and module responsibilities](#02-imports-and-module-responsibilities) · 03. [Application lifecycle and entry points](#03-application-lifecycle-and-entry-points) · 04. [Scenes, reset, pause and global state](#04-scenes-reset-pause-and-global-state) · 05. [Entities, properties and lifecycle](#05-entities-properties-and-lifecycle) · 06. [Input, actions and virtual buttons](#06-input-actions-and-virtual-buttons) · 07. [Rules, timers and scheduling](#07-rules-timers-and-scheduling) · 08. [Movement, collisions and zones](#08-movement-collisions-and-zones) · 09. [Graphics primitives and entity graphics](#09-graphics-primitives-and-entity-graphics) · 10. [Procedural graphics generators](#10-procedural-graphics-generators) · 11. [Transformations and animation](#11-transformations-and-animation) · 12. [Camera and coordinate systems](#12-camera-and-coordinate-systems) · 13. [Backgrounds, particles and trails](#13-backgrounds-particles-and-trails) · 14. [Responsive layout and viewport](#14-responsive-layout-and-viewport) · 15. [UI text, styles, states and themes](#15-ui-text-styles-states-and-themes) · 16. [Dashboard components and charts](#16-dashboard-components-and-charts) · 17. [Grid and tilemaps](#17-grid-and-tilemaps) · 18. [Tile collision and platformer](#18-tile-collision-and-platformer) · 19. [Navigation, visibility and spatial queries](#19-navigation-visibility-and-spatial-queries) · 20. [Movement behaviors and AI](#20-movement-behaviors-and-ai) · 21. [Tile interactions](#21-tile-interactions) · 22. [Physics](#22-physics) · 23. [Simulation and SimSpec](#23-simulation-and-simspec) · 24. [Parameter binding](#24-parameter-binding) · 25. [Measurements, history and statistics](#25-measurements-history-and-statistics) · 26. [Experiment series](#26-experiment-series) · 27. [Optional DataLab integration](#27-optional-datalab-integration) · 28. [Scene transitions and screen effects](#28-scene-transitions-and-screen-effects) · 29. [Audio, sound presets and sound sequences](#29-audio-sound-presets-and-sound-sequences) · 30. [Update and rendering order](#30-update-and-rendering-order) · 31. [Runtime limitations and common mistakes](#31-runtime-limitations-and-common-mistakes)

## 01. Runtime and compatibility

The framework uses a Python-2-conscious syntax subset in Core and Sim, but that is not proof every feature runs in every Skulpt/Pygame host. Standard CPython plus Pygame is the local standalone path. Host-driven execution uses Core hooks and the host's Pygame-compatible surface/event APIs. Physics has no Pygame import. `frameCraftSim.load_json(text)` additionally requires `json` in the host; passing a dictionary does not.

## 02. Imports and module responsibilities

```python
import frameCraft as fc
import frameCraftGFX as gfx
import frameCraftUI as ui
import frameCraftPhysics as ph
import frameCraftSim as sim
from frameCraftAgent import AgentEnvironment, AgentComparison
```

| Module | Responsibility | Runtime dependency |
|---|---|---|
| `frameCraft` | Scenes, Core entities, input, callbacks, tilemaps, camera, audio facade | Pygame-compatible runtime for boot/draw and many features |
| `frameCraftGFX` | Procedural geometry, transforms, visual particle effects and backgrounds | Pygame-compatible drawing to render |
| `frameCraftUI` | Layout, text, charts, dashboard compositions | Pygame-compatible drawing/font for render |
| `frameCraftPhysics` | Independent 2D fixed-step physics | Python `math` only |
| `frameCraftSim` | SimSpec, Physics orchestration, measurements, experiments | Headless model works without Pygame; `install()` imports Core/GFX/UI |
| `frameCraftAgent` | Bounded adapter and reproducible comparison of local controller callables | Headless model operations; wraps `frameCraftSim.Simulation` |

## 03. Application lifecycle and entry points

Signatures: `fc.GAME(title, window=(800,600), fps=60, tile=32, background=(16,16,16), debug=False)`, `fc.SCENE(name, **vars_)`, `fc.SCENE_BUILD(name)`; builder signature is `build(ctx)`. Hosted: `FC_BOOT(scene_name=None)`, then host calls `FC_STEP(events, dt)` and `FC_DRAW(screen)`. Standalone: `START(scene_name=None)` / `START_STANDALONE(scene_name=None)` own Pygame loop. Do not start a second loop inside a host. Boot raises if Pygame is unavailable or target scene is not registered.

## FrameCraftContext – Public Runtime Access

`SCENE_BUILD` and `RULE` callbacks receive the singleton runtime context as `ctx` (`FrameCraftContext`). `E(name)` returns the `Entity` or `None`; `all_tag(tag)` returns a list of live matching `Entity` objects. `window` is the configured `(width, height)` tuple in pixels; `tile` is the configured tile size in pixels. `dt` is the latest active-frame delta in seconds (paused rules see `0.0`); `time` is accumulated active runtime seconds. There is no public frame counter.

`vars` is the mutable scene-variable dictionary initialized by `SCENE(name, **vars_)`; read or update entries as `ctx.vars.get('score', 0)` or `ctx.vars['score'] = value`. `down(action)` and `pressed(action)` return booleans for held and newly pressed bound actions. Other application-facing helpers: `in_zone(entity_name, zone_name)` returns a boolean; `grid_step(entity_name, dx, dy)` attempts a cooldown-limited tile move (no explicit return); `bounce(entity_a, entity_b)` reverses one velocity axis (no explicit return); `bounce_walls(entity, top=True, left=True, right=True, bottom=False)` clamps/bounces a pixel-space entity at configured window edges (no explicit return). Entity coordinates and velocities are mutable fields on returned Entity objects.

```python
import frameCraft as fc
import frameCraftGFX as gfx

fc.GAME('Context demo', window=(640, 480), tile=32)
fc.SCENE('main', score=0)

@fc.SCENE_BUILD('main')
def build(ctx):
    player = fc.ENTITY('player', pos=(160, 120), tag='player')
    gfx.set_gfx(player, gfx.ship(size=48))
    fc.BIND('left', ['left', 'a'])

    def update(ctx):
        entity = ctx.E('player')
        if entity is not None and ctx.down('left'):
            entity.x -= 120 * ctx.dt
        ctx.vars['score'] = ctx.vars.get('score', 0) + 1

    fc.RULE(update)

fc.START()
```

## 04. Scenes, reset, pause and global state

`FC_RESET(scene_name=None)` / `RESET(scene_name=None)` rebuild; `GOTO(name)` changes scene and returns `True`; `CURRENT_SCENE()` returns name. `PAUSE()`, `RESUME()`, `TOGGLE_PAUSE()` return the resulting boolean; `IS_PAUSED()` queries it. `SET_GLOBAL(name,value)` requires nonempty string and returns value; `GET_GLOBAL(name,default=None)` reads; `CLEAR_GLOBALS()` clears. Boot clears globals; ordinary scene build does not. Rebuild resets runtime entities, callbacks, timers, scheduled work, input, boards, UI and GFX effects; configuration and globals are not all treated alike. Build registrations inside the scene builder to avoid stale/duplicated scene-owned state. `FC_STOP()`/`STOP()` stop sounds and set runtime stopped.

## 05. Entities, properties and lifecycle

`ENTITY(name, pos=(0,0), tag="", space="px")`; fields: `name, tag, x, y, vx, vy, w, h, alive, solid, trigger, sprite, sprite_center, space, grid_cd, grid_t, data`. `data` is a user dictionary for extension/render metadata, not a declared built-in physics property. GFX metadata is conventionally `data["gfx"]`; GFX transform metadata uses `gfx_angle`/`gfx_scale`. Core entities do not define `angle`.

`RECT(name,w,h,solid=False,trigger=False)`, `TILE_RECT(name,w_tiles,h_tiles,solid=False,trigger=False)`, `SPRITE(name,image,center=True)`, `VEL(name,vx,vy)`. `EXISTS(name)`, `SHOW(name,visible=True)`, `VISIBLE(name)`, `ENABLE(name,enabled=True)`, `ENABLED(name)`, `DESTROY(name)`. Destroy removes from registry/tag index and marks dead. Visibility only affects rendering; enabled state suppresses supported entity updates/input behaviors. Core pixel `x/y` represent center, `w/h` are pixels. `space="tile"` stores grid coordinates; conversion uses configured tile size.

## 06. Input, actions and virtual buttons

`BIND(action,keys)` accepts one key name or list/tuple. `ctx.down(action)` means held; `ctx.pressed(action)` is the rising edge for that input update. `VBUTTON(name,action,rect,label="",visible=True,style=None)` uses integer-like pixel rect `(x,y,w,h)`; `VBUTTON_SHOW(name,visible=True)` changes draw/pointer participation, `VBUTTON_ENABLE(name,enabled=True)` changes whether shared action can be contributed. Hidden is not disabled; disabled suppresses the action from pointer and keyboard sources. Both setters return button or `None`. Styles are optional; disabled visual styling is caller-managed. Keyboard and touch should share semantic actions.

## 07. Rules, timers and scheduling

`RULE(handler)` calls `handler(ctx)` once per normal frame. `PAUSE_RULE(handler)` calls `handler(ctx)` in paused frames. `EVERY(seconds,handler)` repeats `handler(ctx)`; `AFTER(seconds,handler)` schedules one callback; `CANCEL(handle)` and `IS_SCHEDULED(handle)` manage/query schedule. `SEQUENCE(steps,repeat=False,duration=None)` accepts nonempty `(time_seconds, callable)` pairs and returns a schedule handle; steps are sorted, repeated sequences need positive duration. No callback should block or sleep. `REGISTER(name,fn)` supports named callable registration.

## 08. Movement, collisions and zones

`VEL` is pixels/second for px entities; Core integrates with frame `dt`. `GRID_COOLDOWN(name,seconds)`, `GRID_STEP(name,dx,dy)` use cooldown-limited grid moves. `ON_COLLIDE(tagA,tagB,handler)` callback is `handler(ctx,a,b)` on every overlap frame, not begin-only. Core collision is AABB overlap in pixel geometry; `solid` does not resolve or separate bodies. `ZONE(name,rect,tag="",trigger=True)` defines pixel rect; `ctx.in_zone(entity_name,zone_name)` tests entity center. `ctx.bounce(a,b)` and `ctx.bounce_walls(e,top=True,left=True,right=True,bottom=False)` are simple helpers, not rigid-body physics.

## 09. Graphics primitives and entity graphics

`P_RECT(x,y,w,h,fill=(255,255,255),outline=None,width=1,z=0,anchor="center")`, `P_CIRCLE(x,y,r,fill=(255,255,255),outline=None,width=1,z=0,anchor="center")`, `P_POLY(points,fill=(255,255,255),outline=None,width=1,z=0,anchor="center")`, `P_LINE(x1,y1,x2,y2,color=(255,255,255),width=2,z=0,anchor="center")`, `P_TEXT(x,y,text,size=18,color=(255,255,255),z=0,anchor="center")` return part dictionaries. `set_gfx(e,parts)` replaces `e.data["gfx"]`; `add_gfx(e,part)` appends; `draw_entity(screen,ctx,e)` draws them. Only `center` and `topleft` are supported GFX anchors. Center anchor base is entity center; top-left anchor base is entity top-left. Rect x/y denote top-left offsets, so centered rectangle uses `(-w/2,-h/2,w,h)`. Circle x/y are center offsets; polygon points and line endpoints are offsets. Parts sort low z to high z. RGB is used; alpha is not a general GFX-part feature.

## 10. Procedural graphics generators

All listed functions return a list of GFX part dictionaries; `size`, `width`, and `height` are pixels unless noted. They are public constructors, unlike `_build_*` helpers.

```text
ship(size=64, color=(65,145,235), accent=(255,170,45), thrust=False)
rocket(size=64, color=(230,235,245), accent=(235,65,65), thrust=False)
ufo(size=64, color=(145,105,225), accent=(65,235,210))
car(size=64, color=(225,55,55), accent=(245,245,250))
tank(size=64, color=(95,145,85), accent=(185,205,125), turret_angle=0.0)
robot(size=64, color=(155,175,205), accent=(55,225,245))
alien(size=64, color=(105,210,95), accent=(180,245,105))
character(size=64, color=(55,130,225), skin=(235,180,135), hair=(90,55,35))
coin(size=32, color=(255,190,35)); gem(size=32, color=(35,195,245))
star(size=32, color=(255,210,45)); heart(size=32, color=(235,55,80))
key(size=32, color=(245,185,45))
asteroid(size=64, color=(145,135,125), seed=0)
planet(size=96, color=(65,145,220), ring=False, ring_color=(225,195,145))
tree(size=96, color=(65,160,75), seed=0, trunk=(125,85,50))
rock(size=48, color=(135,145,155), seed=0)
cloud(size=96, color=(235,245,255)); bush(size=48, color=(65,155,75), seed=0)
crate(size=64, color=(165,105,55)); barrel(size=64, color=(145,85,40))
platform(width=160, height=40, color=(145,95,55), top=(85,175,65))
ladder(width=32, height=128, color=(165,105,55))
door(size=80, color=(145,85,45), opened=False)
chest(size=64, color=(155,85,35), opened=False)
flag(size=80, color=(235,55,65)); bullet(size=16, color=(65,225,255))
shield(size=96, color=(65,195,255))
```

Generators scale their geometry from a 100-unit design; positive size is required by size-based generators. `platform`/`ladder` require positive width and height. Seeds control procedural variants where provided. Values are RGB tuples; no universal strict channel validation is promised.

## 11. Transformations and animation

`ANIMATE(name,prop,target,duration,easing="linear",repeat=False,pingpong=False)` animates an entity property; easing values are `linear`, `ease_in`, `ease_out`, `ease_in_out`, `sine`, `bounce`. `STOP_ANIMATION(name,prop=None)`, `IS_ANIMATING(name,prop=None)`. Frame animation: `ANIMATE_GFX(name,frames,fps=8.0,repeat=True,pingpong=False)` and `ANIMATE_SPRITE(name,frames,fps=8.0,repeat=True,pingpong=False,center=True)`; frame lists are sequences of GFX part lists or sprite specs respectively. `STOP_FRAMES(name)`, `IS_PLAYING(name)`. Durations are seconds; fps is frames/second.

## 12. Camera and coordinate systems

`CAMERA(x=None,y=None,zoom=None)`, `CAMERA_MOVE(dx,dy)`, `CAMERA_FOLLOW(name,smooth=0.0,deadzone=(0,0),offset=(0,0),axis="both")`, `CAMERA_UNFOLLOW()`, `CAMERA_ZOOM(zoom)`, `CAMERA_SHAKE(strength=8.0,duration=0.3)`, `CAMERA_ZOOM_TO(zoom,duration=0.5)`, `CAMERA_STOP_EFFECTS()`, `CAMERA_BOUNDS(x,y,width,height)`, `CAMERA_CLEAR_BOUNDS()`, `CAMERA_RESET()`, `CAMERA_POSITION()`, `WORLD_TO_SCREEN(x,y)`, `SCREEN_TO_WORLD(x,y)`. Follow axis accepts `both`, `x`, or `y`; smooth is nonnegative time, deadzone/offset are 2-tuples. Core screen coordinates are x-right/y-down; tile positions are integer grid cells; camera world values are Core pixel coordinates. Physics is separate x-right/y-up and needs explicit conversion/`EntityBinding`.

## 13. Backgrounds, particles and trails

`BACKGROUND(name,seed=0,parallax=True)` selects a procedural background; only `space`, `mountains`, `forest`, `city`, `desert`, `ocean` are supported. `BACKGROUND_CLEAR()` clears it. GFX effects: `effect(name,position=(0,0),intensity=1.0,size=1.0,duration=1.0,direction=0,colors=None)`, built-ins `explosion`, `fire`, `smoke`, `sparks`, `electric`, `dust`, `debris`, `shockwave`, `confetti`; `register_effect(name,profile)` keys `count,speed,life,size,grow,gravity,drag,shape,colors,spread`. Shapes: `circle`, `line`, `rect`, `ring`. Limits: 500 particles, 32 emitters. `emitter(name,position=(0,0),rate=12,**options)` returns object with `set_position(position)`, `stop()`. `update_effects(dt,frame=None)`, `draw_effects(screen,ctx=None)`, `reset_effects()`. Effects are visual-only. Core trail registry: `TRAIL(name,trail)`, `TRAIL_REMOVE(name)`, `TRAIL_SHOW(name,visible=True)`; `Trail(limit=200,color=(65,200,255),width=2,style="line",spacing=0.0,tail_color=None)` with `add(x,y)`, `set_points(points)`, `get_points()`, `clear()`, `draw(screen,ctx=None)`; style `line`/`dots`.

## 14. Responsive layout and viewport

`Layout(width,height,padding=0)`; `remaining()`, `is_portrait()`, `top(size)`, `bottom(size)`, `left(size)`, `right(size)` consume and return `(x,y,w,h)`. Size is nonnegative integer pixels or integer percentage string such as `"25%"`; percentages 0–100. `Row(rect,count,gap=0,weights=None)`, `Column(...)`, `Grid(rect,cols,rows,gap=0)`, `Inset(rect,padding)`, `Anchor(rect,width,height,anchor="center")`, `Wrap(rect,count,min_width,row_height,gap=0)`. Rect is four integers; dimensions/gaps nonnegative; counts/weights validated positive where required. `Viewport(rect,world)` aspect-fits world rect into screen rect; `to_screen(x,y)`, `to_world(x,y)`, `contains(px,py)`. Compute layout from actual screen dimensions; use returned rectangles for VBUTTONs.

## 15. UI text, styles, states and themes

`UI_TEXT(name,x,y,text="",anchor="topleft",z=0,space="screen",entity=None,bind=None,fmt=None,font=None,size=18,color=(255,255,255),bg=None,border=None,border_w=1,pad=4,alpha=255,visible=True,style=None,state=None,states=None,selected=False,disabled=False,hovered=False,pressed=False)`. `space` is `screen` or `entity`; entity requires name. Anchors are `topleft,top,topright,left,center,right,bottomleft,bottom,bottomright`. Bind: `None`, `ctx.vars` key string, callable `(ctx)`, `("var",key)`, `("entity",name,attribute)`. Format: `None`, `{v}` string or callable `(value)`. `UI_HIDE(name,visible=False)`, `UI_RESET()`, `UI_DRAW(screen,ctx,dt=None)`.

Style precedence: item defaults → active `UI_THEME` → `style` → selected state dictionary from `states` → explicit `state` override. State priority is disabled > pressed > hover > selected > normal. Valid state keys: `normal`, `hover`, `pressed`, `selected`, `disabled`. `UI_THEME(style=None)` gets copied theme or sets copied dict; `UI_THEME_REGISTER(name,style)` registers; `UI_THEME_PRESET(name)` selects `dark`, `light`, or registered theme. Theme is module-global and persists through Core scene reset; select it deliberately. Text style supports `font,size,color,bg,border,border_w,pad,alpha`; optional effects `transition_duration,bg_alpha,radius,shadow,bevel,inset,gradient_h,gradient_v,glow`. Alpha may fall back to opaque rendering when unsupported. Transition duration is seconds.

## 16. Dashboard components and charts

`Panel(name,rect,entity,title=None,style=None,z=0)`, `Metric(name,rect,label,bind,style=None,fmt=None,z=0)`, `Status(name,rect,bind,style=None,fmt=None,z=0)`, `Legend(name,rect,entity,entries,style=None,z=0)`, `ProgressBar(name,rect,entity,value,axis,style=None,z=0)`. Dashboard rectangles use screen-pixel `(x,y,w,h)`; component functions require positive dimensions. Legend entries are `(label,color)` pairs. `BarAxis(minimum,maximum,unit="")`, `.position(value,rect)`, `.zero(rect)`; range includes zero and zero-only becomes `[-1,1]`. These helpers create display only, not hit regions.

`LineChart(name,rect,title="",unit="",limit=200,minimum=None,maximum=None,style=None,z=0)` methods: `add(x,y,series="value")`, `set_points(points,series="value")`, `set_color(series,color)`, `get_points(series="value")`, `set_rect(rect)`, `clear(series=None)`, `show(visible=True)`, `remove()`. x/y must be finite; limit positive. Charts are screen-space and draw after/before text according to shared z ordering (chart ties precede text entries).

## 17. Grid and tilemaps

`BOARD(name,w,h,default=0)`, `BOARD_GET(name,x,y,default=None)`, `BOARD_SET(name,x,y,value)`, `BOARD_FILL(name,value)`. `TILEMAP(name,rows)` loads string rows into a board; rows must form the supported rectangular grid. `TILE_DEFINE(name,symbol,solid=False,kind="floor",one_way=False)`, `TILESET(name,style="classic")`, `TILEMAP_SHOW(name,visible=True)`, `TILE_GET(name,x,y,default=None)`, `TILE_SET(name,x,y,symbol)`. Supported tileset styles: `classic`, `dungeon`, `nature`, `industrial`, `space`. `TILE_SIZE(name)` returns `(width,height)` or `None`; `TILE_FIND(name,symbol)` returns row-major `(x,y)` list, or `[]` for unknown board. `TILE_SOLID` treats missing/out-of-bounds as solid; `TILE_WALKABLE` returns false out-of-bounds. `TILE_TO_WORLD(x,y)` / `WORLD_TO_TILE(x,y)` convert using configured tile size.

## 18. Tile collision and platformer

`TILE_COLLISION(name,board=None)` enables tile collision for entity/board. `PLATFORMER(name,board,speed=220.0,gravity=900.0,jump=420.0,max_fall=900.0,climb=150.0,coyote=0.1,buffer=0.12,controls=True,actions=None)` configures platform movement; `JUMP(name)`, `GROUNDED(name)`, `ON_LADDER(name)`, `PLATFORMER_STOP(name)`, `TOUCHING_WALL(name,side=None)`, `TOUCHING_CEILING(name)` query/control it. Speeds, gravity, jump and durations are per second / seconds; Core screen y is down, so platformer gravity is positive downward. Action mapping is a dict when supplied; otherwise implementation defaults apply. Tile collision is distinct from Physics.

## 19. Navigation, visibility and spatial queries

`NEIGHBORS(board,x,y,diagonal=False,blocked=None)` returns coordinate pairs. `FIND_PATH(board,start,goal,diagonal=False,blocked=None)` returns coordinate list including endpoints, or `[]` if unavailable/unreachable. `FOLLOW_PATH(name,path,speed=100.0)`, `NAVIGATE(name,board,goal,speed=100.0,diagonal=False,blocked=None,repath=True)` return success booleans; `NAVIGATION_STATUS(name)` returns `"moving"`/terminal status or `None`. `TILE_RAYCAST(board,start,direction,max_distance=100.0,blocked=None)` returns hit information or `None`; `LINE_OF_SIGHT(board,start,goal,blocked=None)` returns bool. `DISTANCE(name_a,name_b)` returns distance or `None` for missing entities. `IN_RANGE(name_a,name_b,radius)` bool. `CAN_SEE(name_a,name_b,board=None,radius=None)` bool. `NEARBY(name,tag,radius)` list; `NEAREST(name,tag,radius=None)` entity or `None`. `DIRECTION_TO(name_a,name_b)` returns normalized `(dx,dy)` in Core coordinates, `None` if an entity is absent, and `(0.0,0.0)` if positions coincide. `TILE_POSITION(name)` returns integer `(x,y)` for tile entity or converted px entity, otherwise `None`. `TILE_AHEAD(name,board,dx,dy,default=None)` returns tile/default. `CAN_MOVE` and `TILE_MOVE` require cardinal/diagonal step components in the supported direction set; both return bool.

## 20. Movement behaviors and AI

`CHASE(name,target,speed=100.0,radius=None,stop_distance=0.0,board=None)`, `FLEE(name,target,speed=100.0,radius=200.0,board=None)`, `WANDER(name,speed=60.0,radius=150.0,wait=(0.3,1.5),seed=0,board=None)`, `MOVE_TO(name,x,y,speed=100.0,tolerance=1.0)`, `PATROL(name,points,speed=100.0,pingpong=False,wait=0.0,tolerance=1.0)`. `STOP_BEHAVIOR(name)` stops; `BEHAVIOR(name)` returns behavior kind string or `None`. Values are Core pixels/pixels per second and seconds; optional board constrains navigation where supported. These are simple movement helpers, not general autonomous planning.

## 21. Tile interactions

`ON_TILE(name,board,symbol,handler)` and `ON_TILE_LEAVE(...)` register enter/leave callbacks and return the handler. Callback receives exactly `(ctx, entity, x, y)`; symbol is used only as registration filter. One-character symbol and callable required. `COLLECT(board,x,y,replacement=".")`, `OPEN_DOOR(board,x,y)`, `CLOSE_DOOR(board,x,y)`, `TOGGLE_DOOR(board,x,y)` mutate tiles and return success bool. Tile contact callbacks are evaluated after Core collisions in the frame update; destruction/scene change inside callbacks can invalidate later callbacks in that update.

## 22. Physics

World is x-right/y-up; SI recommended, not enforced. Angles degrees, angular speed degrees/s; time seconds. `World(gravity=(0,-9.81),fixed_dt=1.0/120,max_steps=8,bounds=None,max_bodies=128)`; `add(name,body)`, `add_force(model)`, `raycast(origin,direction,max_distance,exclude=None,include_sensors=False)`, `reset_events()`, `tick()`, `step(dt,on_tick=None)`, `kinetic_energy()`. `step` returns executed tick count, caps catch-up at `max_steps`, counts discarded elapsed time. `on_tick(world)` runs after each fixed tick. Body/Circle/Box/Polygon, force models, event records and limitations are specified in [Physics API](../api/physics.md). Discrete pairwise collision can tunnel and stacks can jitter. `EntityBinding(body,entity,scale=1,origin=(0,0))` maps x to `origin.x + body.x*scale`, y to `origin.y - body.y*scale`; entity must be px-space, synchronization is one-way.

## 23. Simulation and SimSpec

`SCHEMA_VERSION == "0.1"`; dictionaries are recursively copied and unknown keys rejected. Root accepted keys: `schemaVersion,title,world,view,parameters,variables,objects,seed,randomSources,forces,controls,actions,events,measurements,tasks,presets,paused`. `tasks` is accepted but has no runtime behavior.

```text
world: gravity,fixed_dt,max_steps,bounds,max_bodies
view: window,scale,origin,background,fps
parameter: default,min,max,step,label,unit
variable: default
object: id,type,position,velocity,mass,radius,size,vertices,angle,static,restitution,friction,drag,gravity_scale,collision,sensor,color,angular_velocity,fixed_rotation,angular_damping,inertia
force: spring(type,a,b,stiffness,rest_length,damping) | pairGravity(type,G,softening) | constant(type,target,force)
control: label,action,keys
randomSource: values,weights
action operation: type,target,value,parameter,speed,angle,variable,amount,effect,position,intensity,size,duration,direction,colors,source
event: on,phase,body,other,min_impulse,min_approach_speed,after,interval,actions
measurement: id,source,unit
preset: id,parameters
```

Object types only `circle`, `box`, `polygon`; valid geometry combinations follow Physics constructors. Forces only `spring`, `pairGravity`, `constant`. Action types only `reset,pause,resume,toggle,step,setVelocity,setPolarVelocity,impulse,increase,decrease,setVariable,addVariable,effect,sampleRandom`; action list max 32. Events `collision|sensor|timer`, phases `begin|stay|end`. Measurement source is `world.kinetic_energy` or `BODY_ID.FIELD`; fields exactly `x,y,vx,vy,ax,ay,mass,speed,kinetic_energy,momentum_x,momentum_y`. IDs nonempty, no dot, not starting `$`. Parameters numeric in bounds, variables numeric defaults. Full precise schema is in [Sim API](../api/sim.md) and [schema reference](../simspec/schema-reference.md).

`Simulation(spec)`, `validate(spec)->True`, `load_json(text)->Simulation`; methods include `reset()`, `update(dt)`, `single_step()`, `measure()`, `action(name)`, `set_parameter`, `preset`, `raycast`, event accessors and `install(scene="simulation")`. `update(dt)` advances only when unpaused and syncs bindings; during an experiment it advances current trial, checks duration/`until`, and prepares/completes trials. `single_step()` forces pause, advances exactly one world tick, runs event/sample path and syncs bindings.

## 24. Parameter binding

`ParameterBinding(target,key,minimum,maximum,step=1,precision=None,unit="")`; target is dict containing key or object with attribute. `get()`, `set(value)`, `change(steps=1)`, `bind_actions(increase_action,decrease_action)`, `update_actions(context=None)`. `update_actions` uses `context.pressed`; if context omitted it resolves Core context. Both or neither action edges yield false. Bounds clamp action changes; direct `set` outside range raises. `Simulation.bind_configuration(configuration)` requires every SimSpec parameter mapped to a `ParameterBinding` with exactly matching bounds; call before installation. It copies values into model and rebuilds, returning `self`. Subsequent `reset()` reapplies current binding values. See the [Sim API example](../api/sim.md#parameters-and-bindings).

## 25. Measurements, history and statistics

`measure()` returns `time`, variables, configured body/world measurements and parameter values as implemented. `configure_history(limit=None,every=None)`, `latest(name,default=None)`, `series(name,limit=None)`, `points(x_name,y_name,limit=None)`, `summary(name,limit=None)`, `clear_history()`. Defaults: 600 history samples, sample every 6 ticks. `bind_measurements(callback,fields)` callback `(field_name,value)`; `unbind_measurements()`. `Statistics()` methods `reset`, `add(value)`, `count_value(value)`, `result`, `histogram(edges)`; variance is population variance. Frequency-only values do not change numeric moments.

## 26. Experiment series

`ExperimentSeries(limit=1000)`; plan with `add(**parameters)`, `sweep(name,start,stop,step,**parameters)`, `repeat(count,seed=None,**parameters)`. `run(simulation,duration,measure=None,until=None,evaluate=None)` starts automatic trials; duration positive seconds; `until(simulation)` returns truthy to stop a trial; `evaluate(simulation)` returns dict. `pause()`, `resume()`, `stop()` return bool; `running()`, `paused()`, `finished()`, `count()`, `completed()`, `progress()`, `current()`, `record(**values)`, `results()`, `series(name)`, `points(x_name,y_name)`, `summary(name)`, `reset()`, `clear()`. `bind_results(callback,fields)` callback `(field_name,value)`; `unbind_results()`. A finished plan must be reset/cleared before editing/rerunning.

## 27. Optional DataLab integration

`Simulation.bind_configuration(dict)` provides a generic adapter point for `ParameterBinding`. No DataLab import or required host service is provided by the library modules. Do not assume a DataLab package or host service.

## 27A. Optional agent environments and comparisons

`frameCraftAgent` is an optional sixth module. `AgentEnvironment(simulation, actions, observations=None, metrics=None)` exposes only declared actions and selected scalar fields returned by `Simulation.measure()`. `reset(seed=None)` resets and pauses; `step(action,ticks=1,reason=None)` and `advance(ticks,until=None)` execute bounded fixed ticks and return observations. `run_info()` records seed, executed agent ticks and copied start parameters. `configure_evaluation(goal=None,failure=None,evaluate=None,max_ticks=None)` sets completion and scoring callbacks; `configure_metrics(metadata)` describes allowed metrics. `configure_trace(enabled=True,limit=500)` enables bounded decision snapshots accessible through `trace()`, `trace_info()` and `clear_trace()`.

`AgentComparison(environment)` registers callables with `add(name,strategy)` and runs them sequentially using `run(seeds,max_ticks,decision_ticks)`. Strategies receive copied observations and return an allowed action name or `{'action': name, 'reason': text}`. The comparison returns result rows; traces remain on the environment and are not embedded in those rows. This adapter does not replace `ExperimentSeries`, does not expose arbitrary model attributes, and rejects adapter-controlled mutation during an active ExperimentSeries. See [Agent API](../api/agent.md) for exact signatures and limitations.

## 28. Scene transitions and screen effects

`TRANSITION(name,effect="curtain",duration=0.8,color=(0,0,0))` effects: `wipe_left,wipe_right,wipe_up,wipe_down,curtain,shutter,blinds,mosaic,iris`; duration finite nonnegative seconds. Returns `False` when a transition is already active; zero duration immediately calls `GOTO` and returns `True`. `IS_TRANSITIONING()`. `FLASH(color=(255,255,255),duration=0.08)`; zero clears flash, invalid negative/nonfinite raises. Transition changes scene at half-duration; overlay covers draw during transition.

## 29. Audio, sound presets and sound sequences

Audio is optional. `AUDIO_AVAILABLE()` detects CodeRoom `_cr_*` mixer or supported native Pygame mixer. Presets (40): movement `jump,double_jump,land,step,dash,bounce,fall,teleport`; collection/state `coin,gem,pickup,powerup,powerdown,heal,unlock,checkpoint`; combat `laser,shoot,missile,explosion,hit,hurt,shield,zap`; world `door_open,door_close,switch,engine,thrust,splash,break,collision`; UI/system `click,hover,confirm,cancel,error,warning,tick,alarm`.

`SOUND_NAMES()` sorted list; `SOUND(name,volume=1.0,pitch=1.0,delay=0.0)` and `TONE(frequency=440.0,duration=0.2,wave="sine",volume=0.5,end_frequency=None,attack=0.005,release=0.05,delay=0.0)` return backend handle or `None`. Volume 0–1; Sound pitch 0.1–4; wave `sine,square,triangle,sawtooth,noise`; backend failure/unavailable returns `None`. `STOP_SOUND(handle)` bool; `STOP_ALL_SOUNDS()` no result; `SOUND_PLAYING(handle)` bool. `VOLUME()` returns current 0–1; `VOLUME(value)` clamps finite value to 0–1 and returns it. `MUTE()`, `UNMUTE()` return no explicit value; `IS_MUTED()` bool.

`SOUND_SEQUENCE(name,events,repeat=False,volume=1.0)` accepts 1–256 tuples `(time_seconds,sound_name[,event_volume[,pitch]])`, ascending nonnegative times, valid preset names; returns `name`. `SOUND_SEQUENCE_STOP(name)`, `SOUND_SEQUENCE_PAUSE(name)`, `SOUND_SEQUENCE_RESUME(name)` return bool; `SOUND_SEQUENCE_PLAYING(name)` bool; `SOUND_SEQUENCE_STOP_ALL()` no explicit result. Sequence time is seconds and advances in Core update; audio still depends on host backend.

## 30. Update and rendering order

Normal `FC_STEP`: input → `dt/time` → flash/effect update → timers → entities/platformer/navigation → property animation → frame animation → scheduled callbacks → sound sequences → rules → Core collisions → tile contacts → camera effects → camera follow. Each stage can stop early after scene change, pause, stop or transition. Paused frames update input, set `ctx.dt=0`, then run pause rules only. Transition frames update input/transition only.

`FC_DRAW`: resize sync → clear/background → tilemaps → trails → entities → GFX particles → virtual buttons → UI text → UI charts; then flash and transition overlay. Entity insertion order; GFX parts ascending z. UI text and charts each have their own ascending-z pass; charts are drawn after all text, not interleaved by z. Host draws to supplied surface; no display flip is promised by `FC_DRAW`.

 · 31. Runtime limitations and common mistakes

- Do not use `SCENE_CHANGE`, `UI_SHOW`, `UI_REMOVE`, `get_gfx`, or other undocumented names; use listed APIs.
- Core `solid` is not Physics collision response. Physics bodies are separate from Core entities.
- Do not mix Physics y-up coordinates directly into Core/GFX y-down pixels.
- `ENTITY` has no built-in `angle`; put custom state in `data` or use GFX transform helpers.
- `ctx.pressed` is an edge, `ctx.down` is held state.
- Hidden and disabled VButtons differ; only disabled suppresses shared keyboard action.
- `dt`/durations/timer intervals are seconds; velocities are coordinate units per second; animation fps is frames/second.
- Build scene-owned UI/controls once per scene build, not each frame.
- Do not assume arbitrary Pygame, fonts, assets, filesystem, network, JSON or audio backend support in a host.
- Do not treat visual particles/effects as physical model results.
- Do not claim continuous collision detection, stable complex stacking, or blanket Skulpt/CodeRoom compatibility.
## 31. Interactive presentations

For the normative `Slide`, `PresentationTheme`, `Presentation`, and `SimulationAdapter` signatures, JSON field types, valid examples, navigation, errors and lifecycle, use [Presentation API](../api/presentation.md). JSON slide simulation names must be explicitly mapped to parameterless Python factories returning fresh `SimulationAdapter` instances. Re-entry restarts the adapter; register rules in `enter` and clean up external resources in `leave`. Do not create a second loop or update an installed simulation twice. Images and automatic external data loading are not implemented. Rendering requires a compatible Pygame host; test host-specific behavior independently.

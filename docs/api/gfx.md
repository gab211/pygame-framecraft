# Graphics API (`frameCraftGFX`)

GFX describes entity-local geometry and optional visual effects. Core uses it during rendering. Coordinates are pixels, origin top-left, x right/y down. Core entity positions are treated as centers; tile-space entities are converted using configured tile size. Pygame-compatible drawing is required to render; constructors themselves return ordinary Python data.

## Contents

- [Parts and rendering](#parts-and-rendering)
- [Attach and transform entity graphics](#attach-and-transform-entity-graphics)
- [Procedural generators](#procedural-generators)
- [Particles and emitters](#particles-and-emitters)
- [Trails](#trails)
- [Background drawing helpers](#background-drawing-helpers)

## Parts and rendering

```python
P_RECT(x, y, w, h, fill=(255,255,255), outline=None, width=1, z=0, anchor="center")
P_CIRCLE(x, y, r, fill=(255,255,255), outline=None, width=1, z=0, anchor="center")
P_POLY(points, fill=(255,255,255), outline=None, width=1, z=0, anchor="center")
P_LINE(x1, y1, x2, y2, color=(255,255,255), width=2, z=0, anchor="center")
P_TEXT(x, y, text, size=18, color=(255,255,255), z=0, anchor="center")
```

Each constructor returns a part `dict`, consumed by `draw_entity(screen,ctx,e)`. Valid part types: `rect`, `circle`, `poly`, `line`, `text`; constructors set the type field. Parts sort by ascending `z`, stable for equal values.

- `anchor="center"` uses the entity center; `anchor="topleft"` uses entity top-left. These are the only implemented anchors.
- Rectangle `x,y` are top-left offsets from the selected base. For a centered rectangle use `P_RECT(-w/2.0,-h/2.0,w,h,...)`.
- Circle `x,y` are center offsets; `r` is radius.
- Polygon `points` is a sequence of local `(x,y)` offsets; renderer skips malformed points and draws with at least three valid points.
- Line endpoints are local offsets.
- Text uses the point as draw position; font failure is silently skipped.
- Colors use RGB; RGBA-like values are reduced to RGB. Channels are converted to integers; there is no universal strict range validation.
- `width` controls line/outline thickness; zero means filled where supported. Positive size/radius expectations are not consistently enforced by primitive constructors.

```python
gfx.set_gfx(player, [
    gfx.P_RECT(-16, -12, 32, 24, fill=(55, 150, 220), z=0),
    gfx.P_CIRCLE(5, -2, 4, fill=(245, 245, 255), z=1),
])
```

## Attach and transform entity graphics

| API | Signature | Return / notes |
|---|---|---|
| `set_gfx` | `set_gfx(e, parts)` | Replaces `e.data["gfx"]`; creates `data={}` when possible. |
| `add_gfx` | `add_gfx(e, part)` | Appends one part. |
| `draw_entity` | `draw_entity(screen, ctx, e)` | Draws attached parts; no-op without Pygame or parts. |
| `set_transform` | `set_transform(e, angle=0.0, scale=1.0)` | Stores angle degrees and positive scale in `e.data`. |
| `set_angle` | `set_angle(e, angle)` | Sets GFX angle in degrees. |
| `rotate` | `rotate(e, delta)` | Adds degree delta. |
| `set_scale` | `set_scale(e, scale)` | Positive scale required. |
| `get_angle` | `get_angle(e)` | Angle, default `0.0`. |
| `get_scale` | `get_scale(e)` | Scale, default `1.0`. |

Core Entity has no `angle` attribute. Transform metadata belongs in `data`; `set_transform` handles it. Camera zoom combines with local scale. `e.data["gfx_screen_space"] = True` opts entity artwork out of Core camera transform (used by UI composition helpers). Updating a mutable part list does not require rebuilding the entity; use `set_gfx` when replacing the whole description.

## Procedural generators

Generators return a list of parts. `size`-based generators scale a 100-unit design and reject nonpositive sizes through `_scaled_parts`. Colors are RGB-like triples. Optional seeds control procedural variation where supplied.

### Vehicles and characters

```text
ship(size=64, color=(65,145,235), accent=(255,170,45), thrust=False)
rocket(size=64, color=(230,235,245), accent=(235,65,65), thrust=False)
ufo(size=64, color=(145,105,225), accent=(65,235,210))
car(size=64, color=(225,55,55), accent=(245,245,250))
tank(size=64, color=(95,145,85), accent=(185,205,125), turret_angle=0.0)
robot(size=64, color=(155,175,205), accent=(55,225,245))
alien(size=64, color=(105,210,95), accent=(180,245,105))
character(size=64, color=(55,130,225), skin=(235,180,135), hair=(90,55,35))
```

### Collectibles and indicators

```text
coin(size=32, color=(255,190,35))
gem(size=32, color=(35,195,245))
star(size=32, color=(255,210,45))
heart(size=32, color=(235,55,80))
key(size=32, color=(245,185,45))
bullet(size=16, color=(65,225,255))
shield(size=96, color=(65,195,255))
```

### Environment and props

```text
asteroid(size=64, color=(145,135,125), seed=0)
planet(size=96, color=(65,145,220), ring=False, ring_color=(225,195,145))
tree(size=96, color=(65,160,75), seed=0, trunk=(125,85,50))
rock(size=48, color=(135,145,155), seed=0)
cloud(size=96, color=(235,245,255))
bush(size=48, color=(65,155,75), seed=0)
crate(size=64, color=(165,105,55))
barrel(size=64, color=(145,85,40))
door(size=80, color=(145,85,45), opened=False)
chest(size=64, color=(155,85,35), opened=False)
flag(size=80, color=(235,55,65))
```

### Platform pieces

```text
platform(width=160, height=40, color=(145,95,55), top=(85,175,65))
ladder(width=32, height=128, color=(165,105,55))
```

`platform` and `ladder` require positive width and height, converted to float. Generators do not return surfaces or Entities; attach the returned part list with `set_gfx`.

## Particles and emitters

Constants: `MAX_PARTICLES = 500`, `MAX_EMITTERS = 32`.

| API | Signature | Return / notes |
|---|---|---|
| `effect` | `effect(name, position=(0,0), intensity=1.0, size=1.0, duration=1.0, direction=0, colors=None)` | Emitted particle count; unknown profile raises `ValueError`. Position pixels, direction degrees. |
| `register_effect` | `register_effect(name, profile)` | Copies profile dict to registry; recognized keys `count,speed,life,size,grow,gravity,drag,shape,colors,spread`. |
| `emitter` | `emitter(name, position=(0,0), rate=12, **options)` | `Emitter`; raises after max emitter count. |
| `update_effects` | `update_effects(dt, frame=None)` | Advances in seconds; repeated same non-`None` frame id is ignored. |
| `draw_effects` | `draw_effects(screen, ctx=None)` | Draws active visual particles. |
| `reset_effects` | `reset_effects()` | Clears particles and emitters. |

Built-in profiles: `explosion`, `fire`, `smoke`, `sparks`, `electric`, `dust`, `debris`, `shockwave`, `confetti`. Shapes: `circle` (default), `line`, `rect`, `ring`. Profile defaults and user overrides are dictionaries; particle velocity/life/size are scaled by effect options as implemented. Particles are visual only and do not enter Physics. There is no alpha fade-out. Core integrates effect update/draw when GFX is available; manual calls are for non-Core integration.

`Emitter` methods: `set_position(self,position)` updates emission location; `stop(self)` marks source inactive. `rate` is emissions per second; stopped emitter is removed by update.

## Trails

`Trail(limit=200,color=(65,200,255),width=2,style="line",spacing=0.0,tail_color=None)` validates positive integer limit, positive width, style `line` or `dots`, nonnegative spacing and RGB values in 0–255. Methods: `add(self,x,y)->bool`, `set_points(self,points)->self`, `get_points(self)->list`, `clear(self)->None`, `draw(self,screen,ctx=None)->None`. Duplicate points and points closer than spacing are rejected. Only the newest `limit` points are retained. Tail color interpolates along points when supplied.

Core registry: `fc.TRAIL(name,trail)`, `fc.TRAIL_REMOVE(name)`, `fc.TRAIL_SHOW(name,visible=True)`. Trail coordinates are world/pixel points and use Context camera transform when passed.

## Background drawing helpers

Core `BACKGROUND(name,seed=0,parallax=True)` selects a procedural background. Supported names: `space`, `mountains`, `forest`, `city`, `desert`, `ocean`; use `BACKGROUND_CLEAR()` to remove. The visual implementation is in GFX and is host-renderer dependent. Background names are not tile-set names.
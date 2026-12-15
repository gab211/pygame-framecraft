# Graphics API (`frameCraftGFX`)

GFX describes entity-local geometry and draws it in screen pixels. Screen origin is top-left, x right/y down; primitive offsets are relative to the entity's rendered center/anchor. RGB is used (RGBA input is reduced to RGB); colors are integer-like channel tuples. Parts may have `z`, drawn low to high.

## Primitive descriptions

`P_RECT(x,y,w,h,fill=None,outline=None,width=1,z=0)`, `P_CIRCLE(x,y,r,fill=None,outline=None,width=1,z=0)`, `P_POLY(pts,fill=None,outline=None,width=1,z=0)`, `P_LINE(x1,y1,x2,y2,color=(255,255,255),width=2,z=0)`, and `P_TEXT(x,y,text,size=18,color=(255,255,255),z=0)` create dictionaries consumed by `draw_entity(screen,ctx,e)`. `set_gfx(entity, parts)` stores parts in `entity.data['gfx']`; `get_gfx(entity)` retrieves them. `draw_entity` silently does nothing when Pygame/description is unavailable. Text/font rendering is best-effort.

`MAX_PARTICLES=500` and `MAX_EMITTERS=32` bound visual state. Nine built-in profiles are `explosion`, `fire`, `smoke`, `sparks`, `electric`, `dust`, `debris`, `shockwave`, and `confetti`.

## Effects

`effect(name, position=(0,0), intensity=1.0, size=1.0, duration=1.0, direction=0, colors=None)` emits a one-shot burst and returns the emitted count. Position/direction are screen pixels/degrees; intensity scales count, duration scales life, size scales particle size and velocity. Unknown profile raises `ValueError`.

`register_effect(name, profile)` registers a copied custom profile. Recognized profile properties used by the implementation: `count`, `speed`, `life`, `size`, `grow`, `gravity`, `drag`, `spread`, `shape`, `colors`. Shapes include circle (default), line, rect and ring. Particle colors are palette-selected.

`emitter(name, position=(0,0), rate=10, **options)` returns a source object; sources support `set_position(position)`, `stop()` and movement through their position setter/API. Emitters continuously spawn at the configured rate while active. `update_effects(dt)` advances particle/emitter state; `draw_effects(screen)` draws it; `reset_effects()` clears particles and emitters. Integrators must call update and draw (Core's render/update integration is responsible where wired).

These effects are visual-only and never create Physics bodies. Particle lifetime removes particles, but there is no alpha fade-out implementation; particles render in screen coordinates. Capacity truncates additional particles/sources.
# frameCraftGFX.py
# Geometry rendering helper for frameCraft.
# Compatible with CodeRoom pygame-light and standard pygame where supported.
# Usage: attach specs to e.data["gfx"] = [ ... parts ... ]
# Then call draw_entity(screen, ctx, e) from frameCraft render loop.

try:
    import pygame
except Exception:
    pygame = None

import math
import random

# ---------- small utils ----------

def _is_list(x):
    return isinstance(x, (list, tuple))

def _safe_int(x, d=0):
    try:
        return int(x)
    except Exception:
        return d

def _safe_float(x, d=0.0):
    try:
        return float(x)
    except Exception:
        return float(d)

def _col(c, default=(255,255,255)):
    # Accept (r,g,b) or (r,g,b,a) -> use rgb
    if c is None:
        return default
    if _is_list(c) and len(c) >= 3:
        return (_safe_int(c[0]), _safe_int(c[1]), _safe_int(c[2]))
    return default

def _sort_z(parts):
    # parts: list of dicts with optional 'z'
    try:
        return sorted(parts, key=lambda p: _safe_int(p.get("z", 0)))
    except Exception:
        return parts


# Bounded, visual-only particle simulation. These objects never enter Physics.
MAX_PARTICLES = 500
MAX_EMITTERS = 32
_PARTICLES = []
_EMITTERS = []
_PROFILES = {}
_LAST_UPDATE = None
_DEFAULT_PROFILES = {
    "explosion": {"count":36,"speed":150,"life":.8,"size":4,"gravity":90,"colors":[(255,190,50),(255,70,20)]},
    "fire": {"count":12,"speed":42,"life":.8,"size":6,"gravity":-25,"colors":[(255,190,40),(255,65,10)]},
    "smoke": {"count":10,"speed":24,"life":1.8,"size":5,"grow":12,"gravity":-12,"colors":[(100,100,100),(180,180,180)]},
    "sparks": {"count":18,"speed":260,"life":.35,"size":2,"gravity":130,"colors":[(255,240,100),(255,120,20)]},
    "electric": {"count":12,"speed":110,"life":.22,"size":2,"shape":"line","colors":[(120,210,255)]},
    "dust": {"count":20,"speed":55,"life":.9,"size":4,"gravity":-5,"colors":[(170,145,110),(210,190,150)]},
    "debris": {"count":20,"speed":125,"life":1.1,"size":5,"gravity":120,"shape":"rect","colors":[(120,100,80),(180,150,110)]},
    "shockwave": {"count":1,"speed":0,"life":.45,"size":4,"grow":100,"shape":"ring","colors":[(255,230,170)]},
    "confetti": {"count":30,"speed":65,"life":2.2,"size":5,"gravity":100,"shape":"rect","colors":[(255,50,80),(50,180,255),(255,210,40),(80,220,120)]}
}

def _particle(profile, position, size, duration, direction, colors):
    if len(_PARTICLES) >= MAX_PARTICLES: return
    angle=math.radians(direction+random.uniform(-180,180)*profile.get("spread",1))
    speed=profile.get("speed",60)*random.uniform(.55,1.35)*size
    palette=colors or profile.get("colors",[(255,255,255)])
    life=max(.01,profile.get("life",1)*duration)
    _PARTICLES.append({"x":float(position[0]),"y":float(position[1]),"vx":math.cos(angle)*speed,"vy":math.sin(angle)*speed,"life":life,"maxlife":life,"size":max(1,profile.get("size",3)*size),"grow":profile.get("grow",0)*size,"gravity":profile.get("gravity",0),"drag":profile.get("drag",0),"color":palette[random.randrange(len(palette))],"shape":profile.get("shape","circle"),"angle":angle})

def effect(name, position=(0,0), intensity=1.0, size=1.0, duration=1.0, direction=0, colors=None):
    """Spawn a one-shot profile. Intensity scales count; duration scales lifetime; size scales geometry and velocity."""
    profile=_PROFILES.get(name,_DEFAULT_PROFILES.get(name))
    if profile is None: raise ValueError("Unknown effect profile: %s" % name)
    p=dict(profile); count=min(MAX_PARTICLES-len(_PARTICLES),max(0,int(p.get("count",10)*max(0,intensity))))
    if name == "shockwave":
        if len(_PARTICLES) >= MAX_PARTICLES: return 0
        life=max(.01,p.get("life",.45)*duration); palette=colors or p["colors"]
        _PARTICLES.append({"x":position[0],"y":position[1],"vx":0,"vy":0,"life":life,"maxlife":life,"size":p.get("size",4)*size,"grow":p.get("grow",100)*size,"gravity":0,"drag":0,"color":palette[0],"shape":"ring","angle":0})
        return 1
    for unused in range(count): _particle(p,position,size,duration,direction,colors)
    return count

def register_effect(name, profile):
    """Register a dict profile: count,speed,life,size,grow,gravity,drag,shape,colors,spread."""
    _PROFILES[name]=dict(profile)

class Emitter(object):
    def __init__(self,name,position,rate,options):
        self.name=name; self.position=position; self.rate=max(0,float(rate)); self.options=options; self.acc=0.0; self.active=True
    def set_position(self,position): self.position=position
    def stop(self): self.active=False

def emitter(name,position=(0,0),rate=12,**options):
    if len(_EMITTERS)>=MAX_EMITTERS: raise ValueError("Maximum active emitters reached")
    source=Emitter(name,position,rate,options); _EMITTERS.append(source); return source

def update_effects(dt,frame=None):
    global _LAST_UPDATE
    if frame is not None and frame==_LAST_UPDATE: return
    _LAST_UPDATE=frame; dt=max(0,float(dt))
    for source in list(_EMITTERS):
        if source.active:
            source.acc+=dt*source.rate; n=int(source.acc); source.acc-=n
            for unused in range(min(n,MAX_PARTICLES-len(_PARTICLES))): effect(source.name,source.position,**source.options)
    for p in _PARTICLES:
        p["life"]-=dt; factor=max(0,1-p["drag"]*dt); p["vx"]*=factor; p["vy"]=p["vy"]*factor+p["gravity"]*dt
        p["x"]+=p["vx"]*dt; p["y"]+=p["vy"]*dt; p["size"]=max(1,p["size"]+p["grow"]*dt)
    _PARTICLES[:]=[p for p in _PARTICLES if p["life"]>0]
    _EMITTERS[:]=[source for source in _EMITTERS if source.active]

def reset_effects():
    global _LAST_UPDATE
    _PARTICLES[:]=[]; _EMITTERS[:]=[]; _LAST_UPDATE=None

def draw_effects(screen):
    if pygame is None: return
    for p in _PARTICLES:
        x=int(p["x"]); y=int(p["y"]); r=max(1,int(p["size"]))
        try:
            if p["shape"]=="ring": pygame.draw.circle(screen,p["color"],(x,y),r,max(1,int(r*.08)))
            elif p["shape"]=="line": pygame.draw.line(screen,p["color"],(x,y),(int(x+math.cos(p["angle"])*r*3),int(y+math.sin(p["angle"])*r*3)),max(1,r//2))
            elif p["shape"]=="rect": pygame.draw.rect(screen,p["color"],pygame.Rect(x-r,y-r,r*2,r*2),0)
            else: pygame.draw.circle(screen,p["color"],(x,y),r,0)
        except Exception: pass

# ---------- coordinate model ----------
# Local coords are relative to entity center by default.
# If part has 'anchor': 'topleft', local coords are relative to entity top-left.

def _entity_center_px(ctx, e):
    # replicate frameCraft behavior: e.x/e.y are treated as center in px space.
    # (In frameCraft, sprite_center True uses center; rect fallback uses AABB based on center)
    ex = _safe_float(getattr(e, "x", 0.0), 0.0)
    ey = _safe_float(getattr(e, "y", 0.0), 0.0)
    # tile-space support (optional)
    if getattr(e, "space", "px") == "tile":
        t = _safe_float(getattr(ctx, "tile", 32.0), 32.0)
        return (ex * t + t/2.0, ey * t + t/2.0)
    return (ex, ey)

def _entity_topleft_px(ctx, e):
    cx, cy = _entity_center_px(ctx, e)
    w = _safe_float(getattr(e, "w", 0.0), 0.0)
    h = _safe_float(getattr(e, "h", 0.0), 0.0)
    return (cx - w/2.0, cy - h/2.0)

def _apply_anchor(ctx, e, part, cx, cy):
    anchor = part.get("anchor", "center")
    if anchor == "topleft":
        tx, ty = _entity_topleft_px(ctx, e)
        return (tx, ty)
    # default: center
    return (cx, cy)

# ---------- shape constructors (AI-friendly) ----------
# Each returns a dict part spec.

def P_RECT(x, y, w, h, fill=(255,255,255), outline=None, width=1, z=0, anchor="center"):
    return {"t":"rect","x":x,"y":y,"w":w,"h":h,"fill":fill,"outline":outline,"width":width,"z":z,"anchor":anchor}

def P_CIRCLE(x, y, r, fill=(255,255,255), outline=None, width=1, z=0, anchor="center"):
    return {"t":"circle","x":x,"y":y,"r":r,"fill":fill,"outline":outline,"width":width,"z":z,"anchor":anchor}

def P_POLY(points, fill=(255,255,255), outline=None, width=1, z=0, anchor="center"):
    # points: [(x,y), ...] local coords
    return {"t":"poly","pts":points,"fill":fill,"outline":outline,"width":width,"z":z,"anchor":anchor}

def P_LINE(x1, y1, x2, y2, color=(255,255,255), width=2, z=0, anchor="center"):
    return {"t":"line","x1":x1,"y1":y1,"x2":x2,"y2":y2,"color":color,"width":width,"z":z,"anchor":anchor}

def P_TEXT(x, y, text, size=18, color=(255,255,255), z=0, anchor="center"):
    return {"t":"text","x":x,"y":y,"text":text,"size":size,"color":color,"z":z,"anchor":anchor}

# ---------- attach helpers ----------

def set_gfx(e, parts):
    # parts: list of dict specs
    if not hasattr(e, "data") or e.data is None:
        try:
            e.data = {}
        except Exception:
            return
    e.data["gfx"] = parts

def add_gfx(e, part):
    if not hasattr(e, "data") or e.data is None:
        try:
            e.data = {}
        except Exception:
            return
    if "gfx" not in e.data or e.data["gfx"] is None:
        e.data["gfx"] = []
    e.data["gfx"].append(part)

# ---------- draw ----------

def draw_entity(screen, ctx, e):
    if pygame is None:
        return
    if not hasattr(e, "data") or not e.data:
        return
    parts = e.data.get("gfx")
    if not parts:
        return

    cx, cy = _entity_center_px(ctx, e)

    for p in _sort_z(parts):
        t = p.get("t")
        base_x, base_y = _apply_anchor(ctx, e, p, cx, cy)

        if t == "rect":
            x = _safe_float(p.get("x", 0.0), 0.0) + base_x
            y = _safe_float(p.get("y", 0.0), 0.0) + base_y
            w = _safe_float(p.get("w", 0.0), 0.0)
            h = _safe_float(p.get("h", 0.0), 0.0)
            r = pygame.Rect(_safe_int(x), _safe_int(y), _safe_int(w), _safe_int(h))
            fill = p.get("fill", None)
            outline = p.get("outline", None)
            width = _safe_int(p.get("width", 1), 1)
            if fill is not None:
                pygame.draw.rect(screen, _col(fill), r, 0)
            if outline is not None:
                pygame.draw.rect(screen, _col(outline), r, width)

        elif t == "circle":
            x = _safe_float(p.get("x", 0.0), 0.0) + base_x
            y = _safe_float(p.get("y", 0.0), 0.0) + base_y
            rr = _safe_int(p.get("r", 5), 5)
            fill = p.get("fill", None)
            outline = p.get("outline", None)
            width = _safe_int(p.get("width", 1), 1)
            if fill is not None:
                pygame.draw.circle(screen, _col(fill), (_safe_int(x), _safe_int(y)), rr, 0)
            if outline is not None:
                pygame.draw.circle(screen, _col(outline), (_safe_int(x), _safe_int(y)), rr, width)

        elif t == "poly":
            pts = p.get("pts", [])
            out = []
            for q in pts:
                if not _is_list(q) or len(q) < 2:
                    continue
                px = _safe_float(q[0], 0.0) + base_x
                py = _safe_float(q[1], 0.0) + base_y
                out.append((_safe_int(px), _safe_int(py)))
            if len(out) >= 3:
                fill = p.get("fill", None)
                outline = p.get("outline", None)
                width = _safe_int(p.get("width", 1), 1)
                if fill is not None:
                    pygame.draw.polygon(screen, _col(fill), out, 0)
                if outline is not None:
                    pygame.draw.polygon(screen, _col(outline), out, width)

        elif t == "line":
            x1 = _safe_float(p.get("x1", 0.0), 0.0) + base_x
            y1 = _safe_float(p.get("y1", 0.0), 0.0) + base_y
            x2 = _safe_float(p.get("x2", 0.0), 0.0) + base_x
            y2 = _safe_float(p.get("y2", 0.0), 0.0) + base_y
            color = _col(p.get("color", (255,255,255)))
            width = _safe_int(p.get("width", 2), 2)
            pygame.draw.line(screen, color, (_safe_int(x1), _safe_int(y1)), (_safe_int(x2), _safe_int(y2)), width)

        elif t == "text":
            # Text is optional; if font fails in Skulpt env it should silently no-op.
            try:
                x = _safe_float(p.get("x", 0.0), 0.0) + base_x
                y = _safe_float(p.get("y", 0.0), 0.0) + base_y
                txt = p.get("text", "")
                size = _safe_int(p.get("size", 18), 18)
                color = _col(p.get("color", (255,255,255)))
                font = pygame.font.Font(None, size)
                surf = font.render(str(txt), 1, color)
                screen.blit(surf, (_safe_int(x), _safe_int(y)))
            except Exception:
                pass
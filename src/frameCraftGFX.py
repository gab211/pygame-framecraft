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


class Trail(object):
    def __init__(self, limit=200, color=(65,200,255), width=2,
                 style="line", spacing=0.0, tail_color=None):
        if not isinstance(limit, int) or isinstance(limit, bool) or limit <= 0:
            raise ValueError("limit must be a positive integer")
        if not isinstance(width, (int, float)) or isinstance(width, bool) or width <= 0:
            raise ValueError("width must be positive")
        if style not in ("line", "dots"):
            raise ValueError("style must be 'line' or 'dots'")
        try:
            spacing = float(spacing)
        except Exception:
            raise ValueError("spacing must be nonnegative")
        if spacing < 0:
            raise ValueError("spacing must be nonnegative")
        self.limit = limit
        self._color = self._validate_color(color)
        self._tail_color = None if tail_color is None else self._validate_color(tail_color)
        self.width = float(width)
        self.style = style
        self.spacing = spacing
        self._points = []

    @property
    def color(self):
        return self._color

    @property
    def tail_color(self):
        return self._tail_color

    def _validate_color(self, color):
        if not _is_list(color) or len(color) != 3:
            raise ValueError("color must be an RGB tuple")
        try:
            values = tuple(_safe_int(channel, None) for channel in color)
        except Exception:
            raise ValueError("color must contain integer RGB values")
        if None in values or any(channel < 0 or channel > 255 for channel in values):
            raise ValueError("color channels must be between 0 and 255")
        return _col(values)

    def add(self, x, y):
        try:
            point = (float(x), float(y))
        except Exception:
            raise ValueError("point coordinates must be numbers")
        if self._points:
            last_x, last_y = self._points[-1]
            if point == (last_x, last_y):
                return False
            dx, dy = point[0] - last_x, point[1] - last_y
            if self.spacing > 0.0 and dx*dx + dy*dy < self.spacing*self.spacing:
                return False
        self._points.append(point)
        if len(self._points) > self.limit:
            del self._points[0]
        return True

    def set_points(self, points):
        if not _is_list(points):
            raise ValueError("points must be a list or tuple")
        self._points = []
        for point in points:
            if not _is_list(point) or len(point) != 2:
                raise ValueError("each point must be a coordinate pair")
            self.add(point[0], point[1])
        return self

    def get_points(self):
        return list(self._points)

    def clear(self):
        del self._points[:]

    def draw(self, screen, ctx=None):
        if not self._points or pygame is None:
            return
        camera_enabled = bool(ctx is not None and getattr(ctx, "camera_enabled", False))
        zoom = _safe_float(getattr(ctx, "camera_zoom", 1.0), 1.0) if camera_enabled else 1.0
        points = []
        for x, y in self._points:
            if ctx is not None:
                try:
                    x, y = ctx._world_to_screen(x, y)
                except Exception:
                    pass
            points.append((_safe_int(x), _safe_int(y)))
        n = len(points)
        def point_color(index):
            if self._tail_color is None or n == 1:
                return self._color
            t = index / float(n - 1)
            return tuple(int(self._tail_color[channel] +
                             (self._color[channel] - self._tail_color[channel]) * t)
                         for channel in range(3))
        if self.style == "line":
            if n < 2:
                return
            line_width = max(1, _safe_int(self.width * zoom))
            for index in range(1, n):
                pygame.draw.line(screen, point_color(index), points[index-1],
                                 points[index], line_width)
        else:
            radius = max(1, _safe_int(self.width * zoom))
            for index in range(n):
                pygame.draw.circle(screen, point_color(index), points[index], radius, 0)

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


def _draw_flash(screen, color):
    if pygame is None:
        return
    width, height = screen.get_size()
    pygame.draw.rect(screen, color, pygame.Rect(0, 0, width, height), 0)


def _draw_transition(screen, effect, progress, color):
    if pygame is None:
        return
    w, h = screen.get_size()
    p = max(0.0, min(1.0, float(progress)))
    if p <= 0.0:
        return
    if p >= 1.0:
        pygame.draw.rect(screen, color, pygame.Rect(0, 0, w, h), 0)
        return
    if effect == "wipe_left":
        pygame.draw.rect(screen, color, pygame.Rect(w-int(math.ceil(w*p)), 0, int(math.ceil(w*p)), h), 0)
    elif effect == "wipe_right":
        pygame.draw.rect(screen, color, pygame.Rect(0, 0, int(math.ceil(w*p)), h), 0)
    elif effect == "wipe_up":
        pygame.draw.rect(screen, color, pygame.Rect(0, h-int(math.ceil(h*p)), w, int(math.ceil(h*p))), 0)
    elif effect == "wipe_down":
        pygame.draw.rect(screen, color, pygame.Rect(0, 0, w, int(math.ceil(h*p))), 0)
    elif effect == "curtain":
        width = int(math.ceil(w*0.5*p))
        pygame.draw.rect(screen, color, pygame.Rect(0, 0, width, h), 0)
        pygame.draw.rect(screen, color, pygame.Rect(w-width, 0, width, h), 0)
    elif effect == "shutter":
        height = int(math.ceil(h*0.5*p))
        pygame.draw.rect(screen, color, pygame.Rect(0, 0, w, height), 0)
        pygame.draw.rect(screen, color, pygame.Rect(0, h-height, w, height), 0)
    elif effect == "blinds":
        for i in range(12):
            y1, y2 = int(i*h/12.0), int((i+1)*h/12.0)
            covered = int(math.ceil((y2-y1)*p))
            pygame.draw.rect(screen, color, pygame.Rect(0, y1, w, covered), 0)
    elif effect == "mosaic":
        for row in range(8):
            y1, y2 = int(row*h/8.0), int((row+1)*h/8.0)
            for column in range(12):
                x1, x2 = int(column*w/12.0), int((column+1)*w/12.0)
                delay = 0.35 * (float(column+row) / 18.0)
                local_p = max(0.0, min(1.0, (p-delay)/0.65))
                if local_p <= 0.0:
                    continue
                if local_p >= 1.0:
                    left, top, right, bottom = x1, y1, x2, y2
                else:
                    cx, cy = (x1+x2)/2.0, (y1+y2)/2.0
                    half_w, half_h = (x2-x1)*local_p/2.0, (y2-y1)*local_p/2.0
                    left, top = int(math.floor(cx-half_w)), int(math.floor(cy-half_h))
                    right, bottom = int(math.ceil(cx+half_w)), int(math.ceil(cy+half_h))
                pygame.draw.rect(screen, color, pygame.Rect(left, top, right-left, bottom-top), 0)
    elif effect == "iris":
        cx, cy = w/2.0, h/2.0
        outer = math.sqrt(cx*cx + cy*cy)*1.1 + 2.0
        radius = math.sqrt(cx*cx + cy*cy)*(1.0-p)
        for i in range(48):
            a1, a2 = 2.0*math.pi*i/48.0, 2.0*math.pi*(i+1)/48.0
            points = [(int(round(cx+radius*math.cos(a1))), int(round(cy+radius*math.sin(a1)))),
                      (int(round(cx+outer*math.cos(a1))), int(round(cy+outer*math.sin(a1)))),
                      (int(round(cx+outer*math.cos(a2))), int(round(cy+outer*math.sin(a2)))),
                      (int(round(cx+radius*math.cos(a2))), int(round(cy+radius*math.sin(a2))))]
            pygame.draw.polygon(screen, color, points, 0)

def draw_effects(screen, ctx=None):
    if pygame is None: return
    for p in _PARTICLES:
        x=p["x"]; y=p["y"]
        zoom = _safe_float(getattr(ctx, "camera_zoom", 1.0), 1.0) if ctx is not None and getattr(ctx, "camera_enabled", False) else 1.0
        if ctx is not None and getattr(ctx, "camera_enabled", False):
            try: x, y = ctx._world_to_screen(x, y)
            except Exception: pass
        x=int(x); y=int(y); r=max(1,int(p["size"] * zoom))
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

def set_transform(e, angle=0.0, scale=1.0):
    angle = _safe_float(angle, 0.0)
    scale = _safe_float(scale, 1.0)
    if scale <= 0:
        raise ValueError("scale must be positive")
    if not hasattr(e, "data") or e.data is None:
        try:
            e.data = {}
        except Exception:
            return
    e.data["gfx_angle"] = angle
    e.data["gfx_scale"] = scale

def set_angle(e, angle):
    angle = _safe_float(angle, 0.0)
    if not hasattr(e, "data") or e.data is None:
        try:
            e.data = {}
        except Exception:
            return
    e.data["gfx_angle"] = angle

def rotate(e, delta):
    set_angle(e, get_angle(e) + _safe_float(delta, 0.0))

def set_scale(e, scale):
    scale = _safe_float(scale, 1.0)
    if scale <= 0:
        raise ValueError("scale must be positive")
    if not hasattr(e, "data") or e.data is None:
        try:
            e.data = {}
        except Exception:
            return
    e.data["gfx_scale"] = scale

def get_angle(e):
    if not hasattr(e, "data") or e.data is None:
        return 0.0
    return _safe_float(e.data.get("gfx_angle", 0.0), 0.0)

def get_scale(e):
    if not hasattr(e, "data") or e.data is None:
        return 1.0
    return _safe_float(e.data.get("gfx_scale", 1.0), 1.0)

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
    angle = get_angle(e)
    local_scale = get_scale(e)
    camera_enabled = bool(getattr(ctx, "camera_enabled", False)) and not e.data.get("gfx_screen_space", False)
    camera_zoom = _safe_float(getattr(ctx, "camera_zoom", 1.0), 1.0) if camera_enabled else 1.0
    scale = local_scale * camera_zoom
    transformed = angle != 0.0 or local_scale != 1.0 or camera_enabled
    if transformed:
        rad = angle * math.pi / 180.0
        cos_angle = math.cos(rad)
        sin_angle = math.sin(rad)
    else:
        cos_angle = 1.0
        sin_angle = 0.0

    def transform_point(x, y):
        dx = (x - cx) * local_scale
        dy = (y - cy) * local_scale
        if angle != 0.0:
            x = cx + dx * cos_angle - dy * sin_angle
            y = cy + dx * sin_angle + dy * cos_angle
        else:
            x, y = cx + dx, cy + dy
        if camera_enabled:
            return ctx._world_to_screen(x, y)
        return (x, y)

    for p in _sort_z(parts):
        t = p.get("t")
        base_x, base_y = _apply_anchor(ctx, e, p, cx, cy)

        if t == "rect":
            x = _safe_float(p.get("x", 0.0), 0.0) + base_x
            y = _safe_float(p.get("y", 0.0), 0.0) + base_y
            w = _safe_float(p.get("w", 0.0), 0.0)
            h = _safe_float(p.get("h", 0.0), 0.0)
            if angle != 0.0 or camera_enabled:
                corners = [transform_point(x, y), transform_point(x + w, y),
                           transform_point(x + w, y + h), transform_point(x, y + h)]
                corners = [(_safe_int(q[0]), _safe_int(q[1])) for q in corners]
                fill = p.get("fill", None)
                outline = p.get("outline", None)
                width = _safe_int(p.get("width", 1), 1)
                if width > 0:
                    width = max(1, _safe_int(width * scale))
                if fill is not None:
                    pygame.draw.polygon(screen, _col(fill), corners, 0)
                if outline is not None:
                    pygame.draw.polygon(screen, _col(outline), corners, width)
                continue
            x, y = transform_point(x, y)
            w *= scale
            h *= scale
            r = pygame.Rect(_safe_int(x), _safe_int(y), max(1, _safe_int(w)), max(1, _safe_int(h)))
            fill = p.get("fill", None)
            outline = p.get("outline", None)
            width = _safe_int(p.get("width", 1), 1)
            if width > 0:
                width = max(1, _safe_int(width * scale))
            if fill is not None:
                pygame.draw.rect(screen, _col(fill), r, 0)
            if outline is not None:
                pygame.draw.rect(screen, _col(outline), r, width)

        elif t == "circle":
            x = _safe_float(p.get("x", 0.0), 0.0) + base_x
            y = _safe_float(p.get("y", 0.0), 0.0) + base_y
            rr = _safe_int(p.get("r", 5), 5)
            x, y = transform_point(x, y)
            if rr > 0:
                rr = max(1, _safe_int(rr * scale))
            fill = p.get("fill", None)
            outline = p.get("outline", None)
            width = _safe_int(p.get("width", 1), 1)
            if width > 0:
                width = max(1, _safe_int(width * scale))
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
                px, py = transform_point(px, py)
                out.append((_safe_int(px), _safe_int(py)))
            if len(out) >= 3:
                fill = p.get("fill", None)
                outline = p.get("outline", None)
                width = _safe_int(p.get("width", 1), 1)
                if width > 0:
                    width = max(1, _safe_int(width * scale))
                if fill is not None:
                    pygame.draw.polygon(screen, _col(fill), out, 0)
                if outline is not None:
                    pygame.draw.polygon(screen, _col(outline), out, width)

        elif t == "line":
            x1 = _safe_float(p.get("x1", 0.0), 0.0) + base_x
            y1 = _safe_float(p.get("y1", 0.0), 0.0) + base_y
            x2 = _safe_float(p.get("x2", 0.0), 0.0) + base_x
            y2 = _safe_float(p.get("y2", 0.0), 0.0) + base_y
            x1, y1 = transform_point(x1, y1)
            x2, y2 = transform_point(x2, y2)
            color = _col(p.get("color", (255,255,255)))
            width = _safe_int(p.get("width", 2), 2)
            if width > 0:
                width = max(1, _safe_int(width * scale))
            else:
                width = max(1, width)
            pygame.draw.line(screen, color, (_safe_int(x1), _safe_int(y1)), (_safe_int(x2), _safe_int(y2)), width)

        elif t == "text":
            # Text is optional; if font fails in Skulpt env it should silently no-op.
            try:
                x = _safe_float(p.get("x", 0.0), 0.0) + base_x
                y = _safe_float(p.get("y", 0.0), 0.0) + base_y
                x, y = transform_point(x, y)
                txt = p.get("text", "")
                size = _safe_int(p.get("size", 18), 18)
                if size > 0:
                    size = max(1, _safe_int(size * scale))
                else:
                    size = max(1, size)
                color = _col(p.get("color", (255,255,255)))
                font = pygame.font.Font(None, size)
                surf = font.render(str(txt), 1, color)
                screen.blit(surf, (_safe_int(x), _safe_int(y)))
            except Exception:
                pass


def _build_classic_tile(kind, size, floor_parts=None):
    scale = float(size) / 100.0
    parts = []

    def rect(x, y, w, h, color):
        _rect(parts, x, y, w, h, color, scale, len(parts), width=0)

    def poly(points, color):
        _poly(parts, points, color, scale, len(parts))

    def line(x1, y1, x2, y2, color, width):
        _line(parts, x1, y1, x2, y2, color, width, scale, len(parts))

    def circle(x, y, radius, color):
        _circle(parts, x, y, radius, color, scale, len(parts))

    def floor():
        if floor_parts is None:
            rect(-50, -50, 100, 100, (32,43,65))
            rect(-50, -50, 100, 3, (42,55,80))
            rect(-50, -47, 3, 97, (38,50,73))
            rect(-50, 47, 100, 3, (23,32,50))
        else:
            parts.extend(floor_parts)

    def append_object(generated):
        parts.extend(_offset_parts(generated, -float(size)/2.0,
                                   -float(size)/2.0))

    if kind == "empty":
        return parts
    if kind == "ladder":
        return ladder(width=size*0.68, height=size)
    if kind in ("floor", "switch", "door", "door_open", "coin", "key",
                "chest", "goal", "player", "enemy", "custom"):
        floor()
        if kind == "switch":
            rect(-35,14,70,20,(25,30,45))
            rect(-28,3,56,19,(180,85,20))
            rect(-28,-3,56,17,(245,145,35))
            rect(-25,-3,50,4,(255,205,95))
        elif kind == "door":
            append_object(door(size=size*0.98, opened=False))
        elif kind == "door_open":
            append_object(door(size=size*0.98, opened=True))
        elif kind == "coin":
            append_object(coin(size=size*0.58))
        elif kind == "key":
            append_object(key(size=size*0.70))
        elif kind == "chest":
            append_object(chest(size=size*0.85))
        elif kind == "goal":
            append_object(flag(size=size*0.95, color=(65,225,110)))
        return parts
    if kind == "wall":
        rect(-50,-50,100,100,(25,50,90))
        poly([(-49,-49),(49,-49),(37,-37),(-37,-37)],(115,185,245))
        poly([(-49,-49),(-37,-37),(-37,37),(-49,49)],(75,150,225))
        poly([(49,-49),(49,49),(37,37),(37,-37)],(30,75,135))
        poly([(-49,49),(-37,37),(37,37),(49,49)],(20,55,105))
        rect(-37,-37,74,74,(55,115,190))
        line(-30,-29,12,-29,(105,165,225),3)
        return parts
    if kind == "platform":
        rect(-50,-50,100,27,(20,95,115))
        rect(-50,-50,100,19,(35,185,190))
        rect(-50,-50,100,5,(125,245,225))
        for x in (-34,0,34):
            circle(x,-35,3,(20,95,115))
        return parts
    if kind == "water":
        rect(-50,-50,100,100,(30,105,185))
        rect(-50,-50,100,14,(55,165,225))
        for y in (-25,0,25):
            line(-45,y,-25,y-5,(95,195,245),3)
            line(-25,y-5,-5,y,(95,195,245),3)
            line(10,y,28,y-5,(95,195,245),3)
            line(28,y-5,45,y,(95,195,245),3)
        return parts
    if kind == "hazard":
        rect(-50,34,100,16,(115,35,45))
        for i in range(3):
            x = -48 + i*32
            poly([(x,34),(x+16,-30),(x+32,34)],(235,65,75))
            poly([(x,34),(x+16,-30),(x+12,34)],(255,145,125))
        return parts
    floor()
    return parts


def _build_dungeon_tile(kind, size):
    scale, parts = _scaled_parts(size)
    def rect(x,y,w,h,c): _rect(parts,x,y,w,h,c,scale,len(parts),width=0)
    def line(x1,y1,x2,y2,c,w): _line(parts,x1,y1,x2,y2,c,w,scale,len(parts))
    def circle(x,y,r,c): _circle(parts,x,y,r,c,scale,len(parts))
    if kind == "floor":
        rect(-50,-50,100,100,(50,48,55)); rect(-47,-47,94,94,(85,82,88))
        rect(-46,-46,92,5,(115,110,115)); rect(-46,-41,5,84,(100,96,102))
        rect(-46,40,92,6,(62,60,67))
        line(-30,-18,-17,-8,(65,62,70),2); line(-17,-8,-21,3,(65,62,70),2); line(-17,-8,-8,-12,(65,62,70),2)
    elif kind == "wall":
        rect(-50,-50,100,100,(35,34,42))
        stones=[(-48,-48,46,29), (2,-48,46,29), (-48,-15,22,29), (-23,-15,46,29), (26,-15,22,29), (-48,18,46,30), (2,18,46,30)]
        colors=[(105,100,105),(120,112,110),(95,95,105)]
        for i,(x,y,w,h) in enumerate(stones):
            rect(x,y,w,h,colors[i%3]); rect(x,y,w,4,(150,140,130)); rect(x,y+h-5,w,5,(65,62,70)); rect(x+w-3,y,3,h,(75,70,78))
    elif kind == "platform":
        rect(-50,-50,100,26,(75,43,25)); rect(-50,-50,100,20,(145,85,40)); rect(-50,-50,100,5,(200,135,70))
        line(-35,-37,28,-37,(105,60,30),2)
        for x in (-37,37): rect(x-5,-50,10,26,(75,80,85)); circle(x,-38,3,(145,155,160))
    elif kind == "water":
        rect(-50,-50,100,100,(25,60,75)); rect(-50,-50,100,12,(40,95,105))
        for y in (-25,5,35):
            line(-43,y,-18,y-4,(55,115,125),3); line(-18,y-4,5,y,(55,115,125),3); line(20,y,42,y-3,(75,135,140),2)
    return parts


def _build_nature_tile(kind, size):
    scale, parts = _scaled_parts(size)
    def rect(x,y,w,h,c): _rect(parts,x,y,w,h,c,scale,len(parts),width=0)
    def line(x1,y1,x2,y2,c,w): _line(parts,x1,y1,x2,y2,c,w,scale,len(parts))
    def circle(x,y,r,c): _circle(parts,x,y,r,c,scale,len(parts))
    def poly(points,c): _poly(parts,points,c,scale,len(parts))
    if kind == "floor":
        rect(-50,-50,100,100,(75,145,65))
        for x,y in ((-27,-22),(18,-30),(-5,12),(30,27),(-34,33)):
            line(x,y,x-5,y-9,(45,110,55),2); line(x,y,x+1,y-12,(105,175,70),2); line(x,y,x+6,y-7,(125,195,85),2)
    elif kind == "wall":
        rect(-50,-50,100,100,(145,90,50)); rect(-50,42,100,8,(105,65,40))
        circle(-27,-4,7,(115,70,40)); circle(-29,-6,3,(175,115,65)); circle(20,21,9,(115,70,40)); circle(17,18,4,(175,115,65)); circle(32,-12,5,(185,125,75))
        rect(-50,-50,100,24,(50,125,55)); rect(-50,-50,100,17,(80,175,70)); rect(-50,-50,100,5,(140,210,90))
        for x in (-50,-30,-10,10,30): poly([(x,-34),(x+7,-17),(x+15,-34)],(65,150,60))
    elif kind == "platform":
        rect(-50,-50,100,25,(120,75,40)); rect(-50,-50,100,16,(65,155,65)); rect(-50,-50,100,5,(135,210,95))
        for x in (-42,-12,18): poly([(x,-36),(x+8,-23),(x+15,-36)],(65,155,65))
    elif kind == "water":
        rect(-50,-50,100,100,(35,155,185)); rect(-50,-50,100,13,(65,195,205))
        for y in (-27,3,33):
            line(-44,y,-22,y-5,(115,225,225),3); line(-22,y-5,0,y,(115,225,225),3); line(12,y,32,y-5,(90,205,220),3); line(32,y-5,47,y,(90,205,220),3)
    return parts


def _build_industrial_tile(kind, size):
    scale, parts = _scaled_parts(size)
    def rect(x,y,w,h,c): _rect(parts,x,y,w,h,c,scale,len(parts),width=0)
    def line(x1,y1,x2,y2,c,w): _line(parts,x1,y1,x2,y2,c,w,scale,len(parts))
    def circle(x,y,r,c): _circle(parts,x,y,r,c,scale,len(parts))
    def poly(points,c): _poly(parts,points,c,scale,len(parts))
    if kind == "floor":
        rect(-50,-50,100,100,(45,52,60)); rect(-46,-46,92,92,(75,85,95)); rect(-45,-45,90,5,(105,115,125))
        for x in (-37,37):
            for y in (-37,37): circle(x,y,4,(40,45,50)); circle(x-1,y-1,2,(135,145,155))
        for y in (-12,0,12): rect(-20,y,40,5,(45,55,65))
    elif kind == "wall":
        rect(-50,-50,100,100,(35,40,48)); poly([(-38,-47),(38,-47),(47,-38),(47,38),(38,47),(-38,47),(-47,38),(-47,-38)],(105,115,125))
        rect(-36,-36,72,72,(65,75,85)); rect(-32,-32,64,5,(130,140,150)); rect(-32,27,64,5,(45,55,65))
        for x in (-37,37):
            for y in (-37,37): circle(x,y,5,(35,40,45)); circle(x-1,y-1,3,(160,170,175))
        rect(-21,-10,42,20,(225,165,35)); poly([(-21,-10),(-11,-10),(-1,10),(-11,10)],(35,40,45)); poly([(0,-10),(10,-10),(20,10),(10,10)],(35,40,45))
    elif kind == "platform":
        rect(-50,-50,100,28,(40,45,50)); rect(-50,-50,100,20,(245,185,35))
        for x in (-50,-25,0,25): poly([(x,-50),(x+12,-50),(x+22,-30),(x+10,-30)],(35,40,45))
        rect(-50,-50,100,3,(255,220,100))
    elif kind == "water":
        rect(-50,-50,100,100,(35,105,75)); rect(-50,-50,100,15,(65,175,85))
        for y in (-25,5,35): line(-43,y,-20,y-5,(125,225,100),3); line(-20,y-5,3,y,(125,225,100),3); line(15,y,43,y-4,(95,195,95),3)
        circle(-28,18,5,(75,170,90)); circle(26,-12,4,(105,210,105))
    return parts


def _build_space_tile(kind, size):
    scale, parts = _scaled_parts(size)
    def rect(x,y,w,h,c): _rect(parts,x,y,w,h,c,scale,len(parts),width=0)
    def line(x1,y1,x2,y2,c,w): _line(parts,x1,y1,x2,y2,c,w,scale,len(parts))
    def circle(x,y,r,c): _circle(parts,x,y,r,c,scale,len(parts))
    def poly(points,c): _poly(parts,points,c,scale,len(parts))
    if kind == "floor":
        rect(-50,-50,100,100,(15,22,40)); poly([(-38,-46),(38,-46),(46,-38),(46,38),(38,46),(-38,46),(-46,38),(-46,-38)],(35,48,75))
        rect(-30,-38,60,3,(65,85,115)); line(-32,20,-20,32,(55,80,105),3); line(20,32,32,20,(55,80,105),3); rect(-12,33,24,3,(45,165,200))
    elif kind == "wall":
        rect(-50,-50,100,100,(12,20,38)); poly([(-35,-48),(35,-48),(48,-35),(48,35),(35,48),(-35,48),(-48,35),(-48,-35)],(65,80,120))
        poly([(-28,-37),(28,-37),(37,-28),(37,28),(28,37),(-28,37),(-37,28),(-37,-28)],(30,45,75))
        rect(-29,-29,58,4,(55,215,245)); rect(-29,25,58,4,(55,215,245))
        circle(0,0,18,(20,30,50)); circle(0,0,13,(35,135,180)); circle(0,0,8,(65,225,250)); circle(-2,-2,4,(210,250,255))
    elif kind == "platform":
        rect(-50,-50,100,24,(25,35,65)); rect(-50,-50,100,13,(25,135,185)); rect(-50,-50,100,6,(75,235,255)); rect(-50,-50,100,2,(220,255,255))
        for x in (-36,-12,12,36): rect(x-5,-34,10,4,(85,155,205))
    elif kind == "water":
        rect(-50,-50,100,100,(65,35,125)); rect(-50,-50,100,14,(145,75,210))
        for y in (-25,5,35):
            line(-45,y,-25,y-6,(185,105,245),3); line(-25,y-6,-6,y+3,(185,105,245),3); line(-6,y+3,17,y-5,(150,85,230),3); line(17,y-5,43,y,(150,85,230),3)
        circle(-26,-13,3,(215,165,255)); circle(25,20,4,(190,125,250))
    return parts


def _build_tile_parts(style, kind, size):
    if style == "classic":
        return _build_classic_tile(kind, size)
    generators = {"dungeon":_build_dungeon_tile, "nature":_build_nature_tile,
                  "industrial":_build_industrial_tile, "space":_build_space_tile}
    if style not in generators:
        raise ValueError("unknown tileset style: %s" % style)
    if kind == "empty":
        return []
    if kind in ("floor", "wall", "platform", "water"):
        return generators[style](kind, size)
    floor_parts = generators[style]("floor", size)
    if kind in ("ladder", "hazard"):
        return _build_classic_tile(kind, size)
    if kind in ("player", "enemy", "custom"):
        return floor_parts
    return _build_classic_tile(kind, size, floor_parts)


def _offset_parts(parts, dx, dy):
    shifted = []
    for part in parts:
        copied = dict(part)
        if copied.get("t") == "poly":
            copied["pts"] = [(x+dx, y+dy) for x,y in copied.get("pts", [])]
        elif copied.get("t") == "rect":
            copied["x"] = copied.get("x", 0) + dx
            copied["y"] = copied.get("y", 0) + dy
        elif copied.get("t") == "circle":
            copied["x"] = copied.get("x", 0) + dx
            copied["y"] = copied.get("y", 0) + dy
        elif copied.get("t") == "line":
            for key, delta in (("x1",dx),("x2",dx),("y1",dy),("y2",dy)):
                copied[key] = copied.get(key, 0) + delta
        shifted.append(copied)
    return shifted


def _draw_tilemap(screen, ctx, board):
    if pygame is None or board.tile_defs is None or board.tileset is None or not board.tile_visible:
        return
    t = float(ctx.tile)
    if t <= 0.0:
        return
    world_a = ctx._screen_to_world(0, 0)
    world_b = ctx._screen_to_world(ctx.window[0], ctx.window[1])
    left = max(0, int(math.floor(min(world_a[0], world_b[0]) / t)) - 1)
    top = max(0, int(math.floor(min(world_a[1], world_b[1]) / t)) - 1)
    right = min(board.w - 1, int(math.floor(max(world_a[0], world_b[0]) / t)) + 1)
    bottom = min(board.h - 1, int(math.floor(max(world_a[1], world_b[1]) / t)) + 1)
    if left > right or top > bottom:
        return

    if board.tile_graphics_size != t:
        board.tile_graphics.clear()
        board.tile_graphics_size = t
    zoom = _safe_float(getattr(ctx, "camera_zoom", 1.0), 1.0) if ctx.camera_enabled else 1.0
    render_ctx = _TileRenderContext(ctx, zoom)
    render_ctx.camera_enabled = bool(ctx.camera_enabled)
    for y in range(top, bottom + 1):
        for x in range(left, right + 1):
            symbol = board.cells[y][x]
            definition = board.tile_defs.get(symbol)
            kind = definition.get("kind", "custom") if definition is not None else "custom"
            if kind not in board.tile_graphics:
                board.tile_graphics[kind] = _build_tile_parts(board.tileset, kind, t)
            parts = board.tile_graphics[kind]
            if not parts:
                continue
            cx, cy = (x + 0.5) * t, (y + 0.5) * t
            screen_left, screen_top = ctx._world_to_screen(x*t, y*t)
            screen_right, screen_bottom = ctx._world_to_screen((x+1)*t, (y+1)*t)
            sx = (screen_left + screen_right) / 2.0
            sy = (screen_top + screen_bottom) / 2.0
            tile_entity = render_ctx.tile_entity
            tile_entity.x, tile_entity.y = sx, sy
            tile_entity.w = screen_right - screen_left if ctx.camera_enabled else t
            tile_entity.h = screen_bottom - screen_top if ctx.camera_enabled else t
            tile_entity.space = "px"
            tile_entity.data = {"gfx": parts, "gfx_scale": 1.0, "gfx_angle": 0.0}
            draw_entity(screen, render_ctx, tile_entity)


class _TileRenderContext(object):
    def __init__(self, ctx, zoom):
        self.tile = ctx.tile
        self.camera_enabled = False
        self.camera_zoom = zoom
        self._source = ctx
        self.tile_entity = _TileRenderEntity()

    def _world_to_screen(self, x, y):
        return (x, y)

    def _to_px_center(self, entity):
        return (entity.x, entity.y)

    def _aabb_px(self, entity):
        return pygame.Rect(int(entity.x-entity.w/2.0), int(entity.y-entity.h/2.0),
                           max(1,int(entity.w)), max(1,int(entity.h)))


class _TileRenderEntity(object):
    def __init__(self):
        self.x = 0.0
        self.y = 0.0
        self.w = 0.0
        self.h = 0.0
        self.space = "px"
        self.data = {}


# ---------- procedural space vehicle generators ----------

def _variant(color, factor, toward_white=False):
    values = []
    for channel in color[:3]:
        value = float(channel)
        if toward_white:
            value += (255.0 - value) * factor
        else:
            value *= factor
        values.append(max(0, min(255, int(value))))
    return tuple(values)

def _dark(color):
    return _variant(color, 0.62)

def _light(color):
    return _variant(color, 0.35, True)

def _scaled_parts(size):
    if size <= 0:
        raise ValueError("size must be positive")
    return float(size) / 100.0, []

def _poly(parts, points, fill, scale, z, outline=None, width=1):
    scaled = [(x * scale, y * scale) for x, y in points]
    line_width = max(1.0, width * scale) if width > 0 else width * scale
    parts.append(P_POLY(scaled, fill=fill, outline=outline,
                        width=line_width, z=z, anchor="center"))

def _rect(parts, x, y, w, h, fill, scale, z, outline=None, width=1):
    line_width = max(1.0, width * scale) if width > 0 else width * scale
    parts.append(P_RECT(x * scale, y * scale, w * scale, h * scale,
                        fill=fill, outline=outline, width=line_width,
                        z=z, anchor="center"))

def _circle(parts, x, y, radius, fill, scale, z):
    parts.append(P_CIRCLE(x * scale, y * scale, radius * scale,
                          fill=fill, z=z, anchor="center"))

def _line(parts, x1, y1, x2, y2, color, width, scale, z):
    line_width = max(1.0, width * scale) if width > 0 else width * scale
    parts.append(P_LINE(x1 * scale, y1 * scale, x2 * scale, y2 * scale,
                        color=color, width=line_width, z=z, anchor="center"))

def _mirror(points):
    return [(-x, y) for x, y in points]

def ship(size=64, color=(65,145,235), accent=(255,170,45), thrust=False):
    s, parts = _scaled_parts(size)
    outline = (24,32,55)
    if thrust:
        for x in (-17, 17):
            _poly(parts, [(x-6,29),(x+6,29),(x+3,41),(x,50),(x-4,40)], (245,75,25), s, 0)
            _poly(parts, [(x-3,29),(x+3,29),(x,44)], (255,195,40), s, 1)
            _poly(parts, [(x-2,29),(x+2,29),(x,37)], (255,245,180), s, 2)
    left = [(-8,-20),(-23,-8),(-47,24),(-43,33),(-12,24)]
    _poly(parts, left, _dark(color), s, 10, outline, 2)
    _poly(parts, _mirror(left), _dark(color), s, 10, outline, 2)
    lightwing = [(-10,-16),(-23,-4),(-42,22),(-15,14)]
    _poly(parts, lightwing, color, s, 11)
    _poly(parts, _mirror(lightwing), color, s, 11)
    mark = [(-39,15),(-32,6),(-29,9),(-36,19)]
    _poly(parts, mark, accent, s, 12)
    _poly(parts, _mirror(mark), accent, s, 12)
    for x in (-17, 17):
        _rect(parts, x-6, 10, 12, 22, (150,165,190), s, 20, outline, 2)
        _rect(parts, x-5, 25, 10, 7, outline, s, 21)
        _rect(parts, x-4, 28, 8, 3, accent, s, 22)
    _poly(parts, [(0,-50),(9,-29),(15,7),(11,28),(0,34),(-11,28),(-15,7),(-9,-29)], color, s, 30, outline, 2)
    _poly(parts, [(0,-46),(0,29),(-9,25),(-12,5),(-7,-27)], _light(color), s, 31)
    _poly(parts, [(6,-26),(13,7),(9,25),(4,28)], _dark(color), s, 32)
    _poly(parts, [(0,-27),(7,-13),(7,2),(0,8),(-7,2),(-7,-13)], outline, s, 40)
    _poly(parts, [(0,-23),(5,-11),(5,0),(0,4),(-5,0),(-5,-11)], (20,85,145), s, 41)
    _poly(parts, [(-1,-20),(-1,1),(-4,-1),(-4,-10)], (65,205,245), s, 42)
    _line(parts, -3,-11,-1,-16, (225,250,255), 1.5, s, 43)
    _poly(parts, [(-3,13),(3,13),(3,23),(0,27),(-3,23)], accent, s, 44)
    return parts

def rocket(size=64, color=(230,235,245), accent=(235,65,65), thrust=False):
    s, parts = _scaled_parts(size)
    outline = (24,32,55)
    if thrust:
        _poly(parts, [(-10,30),(10,30),(7,40),(3,38),(0,50),(-6,42)], (245,75,25), s, 0)
        _poly(parts, [(-6,30),(6,30),(0,45)], (255,195,40), s, 1)
        _poly(parts, [(-3,30),(3,30),(0,39)], (255,245,180), s, 2)
    fin = [(-12,1),(-25,16),(-27,33),(-17,27),(-10,24)]
    _poly(parts, fin, accent, s, 10, outline, 2)
    _poly(parts, _mirror(fin), accent, s, 10, outline, 2)
    _poly(parts, [(-14,6),(-23,18),(-24,27),(-18,22)], _light(accent), s, 11)
    _poly(parts, [( -10,21),(10,21),(13,32),(-13,32)], (150,165,190), s, 20, outline, 2)
    _rect(parts, -10,28,20,4,outline,s,21)
    _poly(parts, [(0,-50),(9,-39),(15,-23),(17,-4),(15,14),(11,25),(-11,25),(-15,14),(-17,-4),(-15,-23),(-9,-39)], color, s, 30, outline, 2)
    _poly(parts, [(8,-35),(13,-22),(15,-4),(13,13),(9,23),(5,23),(9,-4)], _dark(color), s, 31)
    _poly(parts, [(-7,-31),(-12,-20),(-14,-4),(-11,12),(-8,17),(-9,-6)], _light(color), s, 32)
    _poly(parts, [(0,-50),(9,-39),(14,-25),(-14,-25),(-9,-39)], accent, s, 40, outline, 2)
    _poly(parts, [(0,-46),(-2,-28),(-10,-28),(-7,-38)], _light(accent), s, 41)
    _circle(parts,0,-7,11,outline,s,50)
    _circle(parts,0,-7,9,(150,165,190),s,51)
    _circle(parts,0,-7,7,(20,85,145),s,52)
    _circle(parts,-2,-9,4,(65,205,245),s,53)
    _circle(parts,-3,-11,1.8,(225,250,255),s,54)
    _rect(parts,-14,12,28,5,accent,s,60)
    return parts

def ufo(size=64, color=(145,105,225), accent=(65,235,210)):
    s, parts = _scaled_parts(size)
    outline = (24,32,55)
    _poly(parts, [(-39,3),(39,3),(30,15),(16,23),(-16,23),(-30,15)], _dark(color), s, 10, outline, 2)
    _poly(parts, [(-24,-4),(-22,-15),(-16,-25),(-8,-30),(0,-32),(8,-30),(16,-25),(22,-15),(24,-4)], (20,85,145), s, 20, outline, 2)
    _poly(parts, [(-20,-6),(-18,-15),(-13,-23),(-5,-28),(2,-28),(-5,-18),(-7,-6)], (65,205,245), s, 21)
    _line(parts,-14,-19,-8,-24,(225,250,255),3,s,22)
    _poly(parts, [(-50,0),(-40,-7),(-23,-11),(23,-11),(40,-7),(50,0),(43,8),(25,12),(-25,12),(-43,8)], color, s, 30, outline, 2)
    _poly(parts, [(-45,0),(-38,-5),(-21,-9),(21,-9),(38,-5),(45,0)], _light(color), s, 31)
    _poly(parts, [(-45,4),(45,4),(40,7),(23,10),(-23,10),(-40,7)], _dark(color), s, 32)
    for x in (-36,-18,0,18,36):
        _circle(parts,x,2,4,outline,s,40)
        _circle(parts,x,2,2.7,accent,s,41)
        _circle(parts,x-0.8,1.2,0.9,(225,250,255),s,42)
    _rect(parts,-9,17,18,6,outline,s,50)
    _rect(parts,-6,18,12,4,accent,s,51)
    return parts

def car(size=64, color=(225,55,55), accent=(245,245,250)):
    s, parts = _scaled_parts(size)
    k=(24,32,55); m=(150,165,190); d=(25,65,100); y=(255,225,110); red=(245,65,55)
    z=0
    for x in (-26,17):
        for yy in (-32,17):
            _rect(parts,x,yy,9,17,(35,40,52),s,z,k,2); z+=1
            _rect(parts,x+2,yy+2,2,13,m,s,z); z+=1
    _poly(parts,[(-14,-49),(14,-49),(21,-42),(24,-25),(24,30),(19,44),(12,48),(-12,48),(-19,44),(-24,30),(-24,-25),(-21,-42)],color,s,z,k,2); z+=1
    _poly(parts,[(-13,-46),(-19,-40),(-21,-24),(-21,28),(-17,38),(-16,-28)],_light(color),s,z); z+=1
    _poly(parts,[(17,-39),(22,-24),(22,29),(17,40),(15,30),(17,-25)],_dark(color),s,z); z+=1
    _rect(parts,-5,-46,3,21,accent,s,z); z+=1
    _rect(parts,2,-46,3,21,accent,s,z); z+=1
    _poly(parts,[(-16,-24),(16,-24),(13,-9),(-13,-9)],d,s,z,k,2); z+=1
    _poly(parts,[(-14,-22),(3,-22),(-4,-11),(-11,-11)],(65,205,245),s,z); z+=1
    _line(parts,-11,-20,-6,-20,(245,250,255),1.5,s,z); z+=1
    _poly(parts,[(-18,-17),(-15,-8),(-15,12),(-19,19)],d,s,z); z+=1
    _poly(parts,[(18,-17),(15,-8),(15,12),(19,19)],d,s,z); z+=1
    _rect(parts,-13,-8,26,21,color,s,z); z+=1
    _rect(parts,-11,-7,4,18,_light(color),s,z); z+=1
    _rect(parts,-5,-8,3,21,accent,s,z); z+=1
    _rect(parts,2,-8,3,21,accent,s,z); z+=1
    _poly(parts,[(-13,15),(13,15),(16,28),(-16,28)],d,s,z,k,2); z+=1
    _poly(parts,[(-11,17),(2,17),(-3,25),(-13,25)],(65,205,245),s,z); z+=1
    _rect(parts,-17,-42,9,5,y,s,z); z+=1
    _rect(parts,8,-42,9,5,y,s,z); z+=1
    _rect(parts,-17,37,10,5,red,s,z,k,2); z+=1
    _rect(parts,7,37,10,5,red,s,z,k,2); z+=1
    _rect(parts,-17,31,34,4,_dark(color),s,z); z+=1
    _rect(parts,-12,44,24,3,k,s,z)
    return parts

def _rotated(points, angle):
    radians=angle*math.pi/180.0
    cosine=math.cos(radians); sine=math.sin(radians)
    return [(x*cosine-y*sine,x*sine+y*cosine) for x,y in points]

def _turret_poly(parts, points, fill, s, z, angle, outline=None, width=1):
    _poly(parts,_rotated(points,angle),fill,s,z,outline,width)

def _turret_circle(parts,x,y,r,fill,s,z,angle,outline=None,width=1):
    radians=angle*math.pi/180.0
    rx=x*math.cos(radians)-y*math.sin(radians)
    ry=x*math.sin(radians)+y*math.cos(radians)
    line_width=max(1.0,width*s) if width>0 else width*s
    parts.append(P_CIRCLE(rx*s,ry*s,r*s,fill=fill,outline=outline,width=line_width,z=z,anchor="center"))

def tank(size=64, color=(95,145,85), accent=(185,205,125), turret_angle=0.0):
    s, parts = _scaled_parts(size)
    k=(24,32,55); m=(150,165,190); t=(35,40,52)
    z=0
    for x in (-35,21):
        _rect(parts,x,-35,14,76,t,s,z,k,2); z+=1
        for y in (-32,-23,-14,-5,4,13,22,31):
            _rect(parts,x+1,y,12,5,(85,95,105),s,z); z+=1
            _rect(parts,x+2,y,10,1,m,s,z); z+=1
    _poly(parts,[(-18,-37),(18,-37),(25,-27),(25,31),(16,41),(-16,41),(-25,31),(-25,-27)],color,s,z,k,2); z+=1
    _poly(parts,[(-17,-34),(16,-34),(21,-26),(-21,-26)],_light(color),s,z); z+=1
    _rect(parts,-22,-24,5,51,_light(color),s,z); z+=1
    _rect(parts,17,-24,5,51,_dark(color),s,z); z+=1
    _rect(parts,-14,24,28,12,_dark(color),s,z,k,2); z+=1
    for y in (26,29,32):
        _line(parts,-11,y,11,y,k,1.5,s,z); z+=1
    _circle(parts,-15,-29,3,(255,225,110),s,z); z+=1
    _circle(parts,15,-29,3,(255,225,110),s,z); z+=1
    angle=float(turret_angle)
    _turret_poly(parts,[(-4,-46),(4,-46),(4,-8),(-4,-8)],_dark(color),s,z,angle,k,2); z+=1
    _turret_poly(parts,[(-3,-44),(-1,-44),(-1,-10),(-3,-10)],accent,s,z,angle); z+=1
    _turret_poly(parts,[(-6,-50),(6,-50),(6,-42),(-6,-42)],k,s,z,angle); z+=1
    _turret_poly(parts,[(-4,-48),(4,-48),(4,-45),(-4,-45)],m,s,z,angle); z+=1
    _turret_poly(parts,[(-13,-16),(13,-16),(19,-6),(16,12),(8,19),(-8,19),(-16,12),(-19,-6)],color,s,z,angle,k,2); z+=1
    _turret_poly(parts,[(-12,-13),(10,-13),(14,-6),(-12,-6),(-15,3)],_light(color),s,z,angle); z+=1
    _turret_circle(parts,0,4,9,_dark(color),s,z,angle,k,2); z+=1
    _turret_circle(parts,0,4,6,accent,s,z,angle); z+=1
    _turret_circle(parts,-2,2,2,_light(accent),s,z,angle)
    return parts

def robot(size=64, color=(155,175,205), accent=(55,225,245)):
    s, parts = _scaled_parts(size)
    k=(24,32,55); m=(150,165,190); w=(245,250,255)
    z=0
    _line(parts,0,-29,0,-45,k,3,s,z); z+=1
    _circle(parts,0,-46,4,accent,s,z); z+=1
    _circle(parts,-1,-47,1.5,w,s,z); z+=1
    for x in (-16,5):
        _rect(parts,x,22,11,20,_dark(color),s,z,k,2); z+=1
        _rect(parts,x+2,25,7,5,m,s,z); z+=1
        _rect(parts,x-3,39,17,9,k,s,z); z+=1
        _rect(parts,x-1,39,13,4,color,s,z); z+=1
    for x in (-32,21):
        _rect(parts,x,0,11,23,_dark(color),s,z,k,2); z+=1
        _circle(parts,x+5.5,2,7,color,s,z); z+=1
        _circle(parts,x+5.5,22,6,m,s,z); z+=1
        _rect(parts,x+2,6,3,10,_light(color),s,z); z+=1
    _rect(parts,-20,-3,40,32,color,s,z,k,2); z+=1
    _rect(parts,-17,0,5,25,_light(color),s,z); z+=1
    _rect(parts,14,0,4,25,_dark(color),s,z); z+=1
    _rect(parts,-12,4,24,13,k,s,z); z+=1
    _rect(parts,-9,7,18,7,accent,s,z); z+=1
    for x in (-7,0,7):
        _circle(parts,x,22,2,k,s,z); z+=1
    _rect(parts,-8,-9,16,8,m,s,z,k,2); z+=1
    _rect(parts,-29,-29,7,16,_dark(color),s,z,k,2); z+=1
    _rect(parts,22,-29,7,16,_dark(color),s,z,k,2); z+=1
    _poly(parts,[(-18,-38),(18,-38),(24,-32),(24,-11),(18,-5),(-18,-5),(-24,-11),(-24,-32)],color,s,z,k,2); z+=1
    _rect(parts,-17,-35,30,3,_light(color),s,z); z+=1
    _rect(parts,-19,-30,38,19,k,s,z); z+=1
    for x in (-9,9):
        _circle(parts,x,-21,5,accent,s,z); z+=1
        _circle(parts,x-1.5,-22.5,1.8,w,s,z); z+=1
    _line(parts,-6,-8,6,-8,_dark(color),2,s,z)
    return parts

def alien(size=64, color=(105,210,95), accent=(180,245,105)):
    s, parts = _scaled_parts(size)
    k=(24,32,55); z=0
    _line(parts,-12,-24,-23,-43,_dark(color),3,s,z); z+=1
    _line(parts,12,-24,23,-43,_dark(color),3,s,z); z+=1
    _circle(parts,-23,-44,5,accent,s,z); z+=1
    _circle(parts,23,-44,5,accent,s,z); z+=1
    for x in (-11,11):
        _line(parts,x,22,x,40,_dark(color),8,s,z); z+=1
        _circle(parts,x,41,7,color,s,z); z+=1
    _line(parts,-13,10,-27,23,_dark(color),7,s,z); z+=1
    _line(parts,13,10,27,23,_dark(color),7,s,z); z+=1
    _circle(parts,-28,24,5,color,s,z); z+=1
    _circle(parts,28,24,5,color,s,z); z+=1
    _poly(parts,[(-12,3),(12,3),(17,17),(12,30),(-12,30),(-17,17)],color,s,z,k,2); z+=1
    _circle(parts,0,17,9,accent,s,z); z+=1
    _circle(parts,-2,14,3,_light(accent),s,z); z+=1
    _poly(parts,[(0,-36),(16,-34),(27,-26),(32,-15),(29,-3),(18,6),(8,11),(-8,11),(-18,6),(-29,-3),(-32,-15),(-27,-26),(-16,-34)],color,s,z,k,2); z+=1
    _poly(parts,[(-25,-24),(-14,-31),(3,-33),(-8,-27),(-23,-17)],_light(color),s,z); z+=1
    eye=[(-24,-21),(-16,-22),(-8,-16),(-6,-7),(-11,-3),(-19,-7),(-24,-14)]
    _poly(parts,eye,k,s,z); z+=1
    _poly(parts,_mirror(eye),k,s,z); z+=1
    _circle(parts,-17,-16,3.5,(245,250,255),s,z); z+=1
    _circle(parts,13,-16,3.5,(245,250,255),s,z); z+=1
    _circle(parts,-12,-10,1.5,(65,205,245),s,z); z+=1
    _circle(parts,18,-10,1.5,(65,205,245),s,z); z+=1
    _line(parts,-5,1,0,3,k,2,s,z); z+=1
    _line(parts,0,3,5,1,k,2,s,z)
    return parts

def character(size=64, color=(55,130,225), skin=(235,180,135), hair=(90,55,35)):
    s, parts = _scaled_parts(size)
    k=(24,32,55); white=(245,250,255); z=0
    _rect(parts,-15,20,12,23,(50,65,95),s,z,k,2); z+=1
    _rect(parts,3,20,12,23,(50,65,95),s,z,k,2); z+=1
    _rect(parts,-18,40,16,9,k,s,z); z+=1
    _rect(parts,2,40,16,9,k,s,z); z+=1
    _rect(parts,-17,45,14,3,white,s,z); z+=1
    _rect(parts,3,45,14,3,white,s,z); z+=1
    _line(parts,-15,3,-23,18,skin,8,s,z); z+=1
    _line(parts,15,3,23,18,skin,8,s,z); z+=1
    _circle(parts,-24,20,5,skin,s,z); z+=1
    _circle(parts,24,20,5,skin,s,z); z+=1
    _poly(parts,[(-12,-4),(12,-4),(23,3),(20,13),(15,11),(16,25),(-16,25),(-15,11),(-20,13),(-23,3)],color,s,z,k,2); z+=1
    _poly(parts,[(-12,0),(-6,0),(-9,21),(-14,21)],_light(color),s,z); z+=1
    _poly(parts,[(11,0),(15,4),(14,22),(9,22)],_dark(color),s,z); z+=1
    _rect(parts,-15,21,30,4,_dark(color),s,z); z+=1
    _rect(parts,-6,-12,12,12,skin,s,z); z+=1
    _circle(parts,-19,-21,5,skin,s,z); z+=1
    _circle(parts,19,-21,5,skin,s,z); z+=1
    _poly(parts,[(-19,-34),(-12,-41),(12,-41),(19,-34),(19,-15),(12,-7),(5,-4),(-5,-4),(-12,-7),(-19,-15)],skin,s,z,k,2); z+=1
    _poly(parts,[(-20,-18),(-23,-35),(-17,-45),(-7,-44),(-2,-50),(6,-45),(16,-46),(22,-36),(20,-20),(15,-27),(12,-34),(4,-29),(-1,-35),(-11,-29),(-15,-31)],hair,s,z,k,2); z+=1
    _poly(parts,[(-17,-39),(-7,-41),(-2,-45),(3,-42),(-6,-38)],_light(hair),s,z); z+=1
    _circle(parts,-8,-21,3.5,k,s,z); z+=1
    _circle(parts,8,-21,3.5,k,s,z); z+=1
    _circle(parts,-9,-22,1.2,white,s,z); z+=1
    _circle(parts,7,-22,1.2,white,s,z); z+=1
    _line(parts,-5,-12,0,-10,k,1.5,s,z); z+=1
    _line(parts,0,-10,5,-12,k,1.5,s,z)
    return parts

def coin(size=32, color=(255,190,35)):
    s, parts = _scaled_parts(size)
    k=(40,35,55); w=(255,255,255)
    d=_dark(color); l1=_light(color); l2=_light(l1); d2=_dark(d)
    z=0
    _circle(parts,0,3,46,d2,s,z); z+=1
    parts[-1]["outline"]=k; parts[-1]["width"]=max(1.0,2*s)
    _circle(parts,0,-2,46,d,s,z); z+=1
    parts[-1]["outline"]=k; parts[-1]["width"]=max(1.0,2*s)
    _circle(parts,0,-3,43,color,s,z); z+=1
    _circle(parts,0,-3,39,l1,s,z); z+=1
    _circle(parts,0,-3,35,d,s,z); z+=1
    _circle(parts,0,-3,32,color,s,z); z+=1
    points=[(0,-27),(6,-12),(22,-11),(10,0),(14,16),(0,8),(-14,16),(-10,0),(-22,-11),(-6,-12)]
    _poly(parts,[(x,y+3) for x,y in points],d,s,z); z+=1
    _poly(parts,points,l1,s,z); z+=1
    _poly(parts,[(0,-27),(0,-4),(-6,-12)],l2,s,z); z+=1
    _poly(parts,[(0,-4),(22,-11),(10,0)],d,s,z); z+=1
    _poly(parts,[(0,-4),(14,16),(0,8)],d,s,z); z+=1
    _line(parts,-34,-22,-28,-30,l2,4,s,z); z+=1
    _line(parts,-28,-30,-18,-36,l2,4,s,z); z+=1
    _circle(parts,-30,-28,3,w,s,z)
    return parts

def gem(size=32, color=(35,195,245)):
    s, parts = _scaled_parts(size)
    w=(255,255,255); l1=_light(color); l2=_light(l1); d=_dark(color); d2=_dark(d)
    z=0
    _poly(parts,[(-47,-12),(-27,-39),(27,-39),(47,-12),(0,47)],color,s,z,(40,35,55),3); z+=1
    _poly(parts,[(-44,-13),(-26,-37),(-14,-13)],l1,s,z); z+=1
    _poly(parts,[(-26,-37),(-10,-37),(-14,-13)],l2,s,z); z+=1
    _poly(parts,[(-10,-37),(10,-37),(15,-13),(-14,-13)],l1,s,z); z+=1
    _poly(parts,[(10,-37),(26,-37),(15,-13)],color,s,z); z+=1
    _poly(parts,[(26,-37),(44,-13),(15,-13)],d,s,z); z+=1
    _poly(parts,[(-44,-10),(-15,-10),(0,43)],d,s,z); z+=1
    _poly(parts,[(-15,-10),(0,43),(0,-10)],l1,s,z); z+=1
    _poly(parts,[(0,-10),(0,43),(15,-10)],color,s,z); z+=1
    _poly(parts,[(15,-10),(0,43),(44,-10)],d2,s,z); z+=1
    _line(parts,-44,-11,44,-11,d,2,s,z); z+=1
    _line(parts,-23,-32,-32,-20,w,3,s,z); z+=1
    _line(parts,-7,-33,4,-33,l2,3,s,z); z+=1
    _poly(parts,[(-11,-7),(-5,-7),(-2,20)],l2,s,z)
    return parts

def star(size=32, color=(255,210,45)):
    s, parts = _scaled_parts(size)
    k=(40,35,55); w=(255,255,255); l1=_light(color); l2=_light(l1); d=_dark(color)
    points=[(0,-49),(12,-16),(47,-15),(19,6),(29,40),(0,20),(-29,40),(-19,6),(-47,-15),(-12,-16)]
    z=0
    _poly(parts,points,color,s,z,k,3); z+=1
    center=(0,0)
    facets=[(points[0],points[1],color),(points[1],points[2],l1),(points[2],points[3],d),(points[3],points[4],color),(points[4],points[5],d),(points[5],points[6],color),(points[6],points[7],l1),(points[7],points[8],color),(points[8],points[9],l2),(points[9],points[0],l1)]
    for a,b,fill in facets:
        _poly(parts,[center,a,b],fill,s,z); z+=1
    _poly(parts,points,None,s,z,k,2); z+=1
    _line(parts,-8,-19,-2,-37,l2,3,s,z); z+=1
    _circle(parts,-5,-28,2,w,s,z)
    return parts

def heart(size=32, color=(235,55,80)):
    s, parts = _scaled_parts(size)
    k=(40,35,55); w=(255,255,255); l1=_light(color); l2=_light(l1); d=_dark(color)
    z=0
    _poly(parts,[(0,-22),(-9,-33),(-19,-38),(-30,-38),(-40,-32),(-47,-22),(-48,-10),(-44,2),(-34,15),(0,47),(34,15),(44,2),(48,-10),(47,-22),(40,-32),(30,-38),(19,-38),(9,-33)],color,s,z,k,3); z+=1
    _poly(parts,[(37,-31),(44,-21),(45,-10),(41,1),(32,13),(0,43),(-23,21),(-5,31),(6,27),(28,7),(36,-7)],d,s,z); z+=1
    _poly(parts,[(-43,-17),(-38,-28),(-29,-34),(-19,-34),(-12,-30),(-24,-28),(-33,-21),(-37,-9),(-36,0),(-41,-6)],l1,s,z); z+=1
    _line(parts,-32,-22,-25,-28,l2,5,s,z); z+=1
    _circle(parts,-35,-15,3.5,w,s,z); z+=1
    _circle(parts,-29,-25,2.5,w,s,z); z+=1
    _line(parts,15,-29,23,-32,l1,3,s,z)
    return parts

def key(size=32, color=(245,185,45)):
    s, parts = _scaled_parts(size)
    k=(40,35,55); w=(255,255,255); l1=_light(color); l2=_light(l1); d=_dark(color)
    z=0
    _poly(parts,[(-13,-7),(45,-7),(49,-3),(49,17),(39,17),(39,7),(31,7),(31,22),(20,22),(20,7),(-13,7)],color,s,z,k,3); z+=1
    _poly(parts,[(-10,3),(46,3),(46,14),(42,14),(42,5),(28,5),(28,19),(23,19),(23,5),(-10,5)],d,s,z); z+=1
    _line(parts,-8,-4,43,-4,l2,3,s,z); z+=1
    for radius, outline, width in ((24,k,15),(22,d,11),(21,color,9),(19,l1,3)):
        line_width=max(1.0,width*s)
        parts.append(P_CIRCLE(-25*s,0, radius*s, fill=None, outline=outline,
                              width=line_width, z=z, anchor="center")); z+=1
    _line(parts,-42,-9,-37,-16,l2,3,s,z); z+=1
    _line(parts,-37,-16,-30,-19,l2,3,s,z)
    return parts

def _seed_value(seed):
    try:
        value=int(seed)
    except Exception:
        value=0
        for char in str(seed):
            value=(value*31+ord(char)) % 2147483647
    return abs(value)

def asteroid(size=64, color=(145,135,125), seed=0):
    s, parts = _scaled_parts(size)
    k=(35,40,55); d=_dark(color); l=_light(color); d2=_dark(d)
    value=_seed_value(seed)
    base=[(-43,-12),(-35,-34),(-12,-44),(11,-41),(36,-29),(45,-8),(39,18),(22,39),(-7,45),(-32,33),(-45,12)]
    points=[]
    for i,(x,y) in enumerate(base):
        delta=((value*(i+3)+i*17) % 9)-4
        points.append((x+delta,y-((value+i*11)%7-3)))
    z=0
    _poly(parts,points,d,s,z,k,2); z+=1
    _poly(parts,[(x*.91,y*.91-2) for x,y in points],color,s,z); z+=1
    _poly(parts,[(-34,-23),(-18,-38),(4,-39),(-5,-28),(-25,-15)],l,s,z); z+=1
    _poly(parts,[(4,-34),(31,-24),(39,-8),(17,-13),(-3,-8)],d,s,z); z+=1
    craters=[(-23,-8,8), (9,-17,6), (25,9,9), (-10,24,7), (-30,17,5)]
    shift=(value%7)-3
    for i,(x,y,radius) in enumerate(craters):
        dx=((value*(i+5)+i*13)%7)-3
        dy=((value*(i+2)+i*9)%7)-3
        rr=radius+((value+i)%3)-1
        _circle(parts,x+dx+shift,y+dy,rr,d2,s,z); z+=1
        _circle(parts,x+dx+shift-1,y+dy-1,max(1,rr-2),_dark(color),s,z); z+=1
        _poly(parts,[(x+dx+shift-radius,y+dy),(x+dx+shift-radius+2,y+dy-2),(x+dx+shift-2,y+dy-rr)],l,s,z); z+=1
    return parts

def planet(size=96, color=(65,145,220), ring=False, ring_color=(225,195,145)):
    s, parts = _scaled_parts(size)
    k=(30,35,55); d=_dark(color); l=_light(color); l2=_light(l)
    z=0
    if ring:
        _poly(parts,[(-49,9),(-42,-1),(-23,-9),(0,-13),(23,-9),(42,-1),(49,9),(43,16),(22,11),(0,8),(-22,11),(-43,16)],_dark(ring_color),s,z); z+=1
        _poly(parts,[(-47,8),(-39,1),(-19,-5),(0,-8),(20,-5),(40,1),(47,8),(39,11),(20,6),(0,3),(-20,6),(-39,11)],ring_color,s,z); z+=1
    _circle(parts,0,0,34,d,s,z); z+=1
    _circle(parts,0,0,31,color,s,z); z+=1
    _poly(parts,[(-26,-15),(-18,-24),(-5,-28),(4,-24),(1,-17),(-10,-14),(-15,-8),(-24,-8)],l,s,z); z+=1
    _poly(parts,[(7,-24),(21,-17),(27,-8),(19,-4),(13,-9),(4,-10)],l2,s,z); z+=1
    _poly(parts,[(-24,2),(-11,-3),(1,0),(7,7),(2,13),(-11,11),(-18,17),(-26,12)],d,s,z); z+=1
    _poly(parts,[(12,6),(26,2),(28,12),(18,23),(7,26),(10,17)],d,s,z); z+=1
    _circle(parts,-13,-18,4,l2,s,z); z+=1
    if ring:
        _poly(parts,[(-49,9),(-42,14),(-22,19),(0,21),(23,19),(42,14),(49,9),(43,18),(22,25),(0,27),(-22,25),(-43,18)],_dark(ring_color),s,z); z+=1
        _poly(parts,[(-42,15),(-22,20),(0,22),(22,20),(42,15)],_light(ring_color),s,z)
    return parts


def _background_random(seed):
    state = [_seed_value(seed) % 2147483647]
    if state[0] == 0:
        state[0] = 1

    def value(a, b):
        state[0] = (state[0] * 16807) % 2147483647
        return a + (b - a) * (state[0] - 1) / 2147483646.0

    return value


def _background_part(t, **values):
    part = {"t": t, "anchor": "topleft"}
    part.update(values)
    return part


def _background_gradient(width, height, top, bottom):
    parts = []
    for i in range(24):
        q = (i + 0.5) / 24.0
        color = tuple(int(top[c] + (bottom[c] - top[c]) * q)
                      for c in range(3))
        y0 = int(height * i / 24.0)
        y1 = int(height * (i + 1) / 24.0)
        parts.append(_background_part("rect", x=0, y=y0, w=width,
                                      h=max(1, y1-y0), fill=color))
    return parts


def _background_hills(w, h, base, amplitude, segments, color, rand):
    heights = [h * (base + rand(-amplitude, amplitude))
               for unused in range(segments)]
    heights.append(heights[0])
    points = [(w * i / float(segments), heights[i])
              for i in range(segments + 1)]
    points.extend([(w, h), (0, h)])
    return _background_part("poly", pts=points, fill=color, outline=None)


def _background_cloud(parts, x, y, size, color):
    for dx, dy, radius in ((-0.30, 0.0, 0.16), (-0.10, -0.09, 0.22),
                           (0.13, -0.12, 0.24), (0.32, 0.0, 0.16)):
        parts.append(_background_part("circle", x=x + dx*size,
                                      y=y + dy*size, r=radius*size, fill=color))
    parts.append(_background_part("rect", x=x-0.30*size, y=y,
                                  w=0.62*size, h=0.15*size, fill=color))


def _background_pine(parts, x, y, size, color):
    points = [(0,-1),(.17,-.62),(.09,-.65),(.24,-.31),(.14,-.35),
              (.30,0),(-.30,0),(-.14,-.35),(-.24,-.31),(-.09,-.65),(-.17,-.62)]
    parts.append(_background_part("poly", pts=[(x+px*size, y+py*size)
                                                for px, py in points],
                                   fill=color, outline=None))


def _background_ground_y(w, h, base, amplitude, segments, x, rand):
    values = [h * (base + rand(-amplitude, amplitude))
              for unused in range(segments)]
    values.append(values[0])
    position = (x % w) / w * segments
    index = min(segments - 1, int(position))
    q = position - index
    return values[index] + (values[index + 1] - values[index]) * q


def _background_shift_parts(parts, x, y, scale=1.0):
    shifted = []
    for part in parts:
        copied = dict(part)
        if copied.get("t") == "poly":
            copied["pts"] = [(x + px*scale, y + py*scale)
                              for px, py in copied.get("pts", [])]
        elif copied.get("t") == "circle":
            copied["x"] = x + copied.get("x", 0.0)*scale
            copied["y"] = y + copied.get("y", 0.0)*scale
            copied["r"] = copied.get("r", 0.0)*scale
        elif copied.get("t") == "rect":
            copied["x"] = x + copied.get("x", 0.0)*scale
            copied["y"] = y + copied.get("y", 0.0)*scale
            copied["w"] = copied.get("w", 0.0)*scale
            copied["h"] = copied.get("h", 0.0)*scale
        elif copied.get("t") == "line":
            for key in ("x1", "x2"):
                copied[key] = x + copied.get(key, 0.0)*scale
            for key in ("y1", "y2"):
                copied[key] = y + copied.get(key, 0.0)*scale
            copied["width"] = copied.get("width", 1)*scale
        copied["anchor"] = "topleft"
        shifted.append(copied)
    return shifted


def _build_space_background(width, height, seed):
    w = float(width)
    h = float(height)
    u = max(0.5, min(2.0, min(w / 1280.0, h / 720.0)))
    rand = _background_random(seed)
    layers = []

    parts = []
    colors = ((5,8,24), (16,22,55), (27,18,58))
    for i in range(24):
        y0 = int(h * i / 24.0)
        y1 = int(h * (i + 1) / 24.0)
        t = (i + 0.5) / 24.0
        if t < 0.5:
            a, b, q = colors[0], colors[1], t * 2.0
        else:
            a, b, q = colors[1], colors[2], (t - 0.5) * 2.0
        color = tuple(int(a[c] + (b[c] - a[c]) * q) for c in range(3))
        parts.append(_background_part("rect", x=0, y=y0, w=w,
                                      h=max(1, y1-y0), fill=color))
    layers.append({"factor": 0.0, "period": None, "parts": parts})

    band_parts = []
    for half, color in ((0.13,(22,25,60)), (0.08,(27,29,69)),
                        (0.035,(32,33,76))):
        upper = []
        lower = []
        for i in range(33):
            x = w * i / 32.0
            center = h * (0.46 + 0.16 * math.sin(2.0 * math.pi * x / w))
            upper.append((x, center - h * half))
            lower.append((x, center + h * half))
        band_parts.append(_background_part("poly", pts=upper + lower[::-1],
                                           fill=color, outline=None, width=1))
    dust_colors = ((65,75,125), (85,80,145), (65,95,145))
    for i in range(65):
        x = rand(0.0, w)
        center = h * (0.46 + 0.16 * math.sin(2.0 * math.pi * x / w))
        y = center + rand(-0.09*h, 0.09*h)
        band_parts.append(_background_part("circle", x=x, y=y, r=1,
                                           fill=dust_colors[i % 3]))
    layers.append({"factor": 0.05, "period": w, "parts": band_parts})

    parts = []
    far_count = max(40, min(180, int(w*h/9000.0)))
    far_colors = ((115,135,180), (150,160,205), (115,145,195), (165,155,205))
    for i in range(far_count):
        parts.append(_background_part("circle", x=rand(0.0,w), y=rand(0.0,h),
                                      r=1, fill=far_colors[i % 4]))
    layers.append({"factor": 0.10, "period": w, "parts": parts})

    parts = []
    for x, y, size, color, ring, ring_color in (
            (w*0.76, h*0.27, min(180*u,h*0.28,w*0.32), (80,100,175), True, (160,145,195)),
            (w*0.16, h*0.72, min(65*u,h*0.12,w*0.15), (145,80,65), False, (0,0,0))):
        for part in planet(size=size, color=color, ring=ring,
                           ring_color=ring_color):
            copied = dict(part)
            if copied.get("t") == "poly":
                copied["pts"] = [(x + px * (size / 100.0),
                                  y + py * (size / 100.0))
                                 for px, py in copied["pts"]]
            else:
                copied["x"] = x + copied.get("x", 0.0) * (size / 100.0)
                copied["y"] = y + copied.get("y", 0.0) * (size / 100.0)
                if "r" in copied:
                    copied["r"] *= size / 100.0
                if "x1" in copied:
                    copied["x1"] = x + copied["x1"] * (size / 100.0)
                    copied["y1"] = y + copied["y1"] * (size / 100.0)
                    copied["x2"] = x + copied["x2"] * (size / 100.0)
                    copied["y2"] = y + copied["y2"] * (size / 100.0)
                if "width" in copied:
                    copied["width"] *= size / 100.0
            copied["anchor"] = "topleft"
            parts.append(copied)
    layers.append({"factor": 0.15, "period": w, "parts": parts})

    parts = []
    middle_count = max(20, min(80, int(w*h/18000.0)))
    middle_colors = ((195,215,255), (225,225,250), (180,205,245), (240,215,170))
    for i in range(middle_count):
        parts.append(_background_part("circle", x=rand(0.0,w), y=rand(0.0,h),
                                      r=max(1,int(rand(1.0,2.2)*u)),
                                      fill=middle_colors[i % 4]))
    layers.append({"factor": 0.25, "period": w, "parts": parts})

    parts = []
    front_count = max(5, min(18, int(w*h/75000.0)))
    for i in range(front_count):
        x, y = rand(0.0,w), rand(0.0,h)
        r = max(1.0, rand(1.5,2.5)*u)
        parts.append(_background_part("circle", x=x, y=y, r=r*2.0,
                                      fill=(65,95,155)))
        parts.append(_background_part("line", x1=x-r*3, y1=y, x2=x+r*3,
                                      y2=y, color=(150,195,245), width=1))
        parts.append(_background_part("line", x1=x, y1=y-r*3, x2=x,
                                      y2=y+r*3, color=(150,195,245), width=1))
        parts.append(_background_part("circle", x=x, y=y, r=r,
                                      fill=(245,250,255)))
    layers.append({"factor": 0.45, "period": w, "parts": parts})
    return layers


def _build_mountains_background(width, height, seed):
    w, h = float(width), float(height)
    u = max(0.5, min(2.0, min(w/1280.0, h/720.0)))
    rand = _background_random(seed)
    layers = []

    parts = _background_gradient(w, h, (55,135,210), (205,235,250))
    x, y = 0.74*w, 0.19*h
    radius = min(43*u, 0.10*h, 0.10*w)
    for rr, color in ((radius*1.35,(180,220,240)),
                      (radius*1.15,(255,240,185)),
                      (radius,(255,225,120))):
        parts.append(_background_part("circle", x=x, y=y, r=rr, fill=color))
    layers.append({"factor":0.0,"period":None,"parts":parts})

    parts = []
    for i in range(5):
        cx = w*(i+0.5)/5.0 + rand(-0.04*w, 0.04*w)
        cy = rand(0.10*h, 0.32*h)
        size = min(rand(105,195)*u, 0.30*w)
        _background_cloud(parts, cx, cy, size, (235,245,250))
    layers.append({"factor":0.05,"period":w,"parts":parts})

    parts = []
    segment = w/7.0
    valleys = [rand(0.46*h,0.56*h) for unused in range(7)]
    valleys.append(valleys[0])
    for i in range(7):
        left, right = i*segment, (i+1)*segment
        peak_x = left + segment*rand(0.30,0.70)
        peak_y = rand(0.19*h,0.37*h)
        a, b, c = (left,valleys[i]), (peak_x,peak_y), (right,valleys[i+1])
        parts.append(_background_part("poly", pts=[a,b,c,(right,h),(left,h)],
                                      fill=(115,155,190), outline=None))
        parts.append(_background_part("poly", pts=[b,c,(right,h),
                         (peak_x+segment*0.08,h)], fill=(85,125,165), outline=None))
        sl = (b[0]+0.26*(a[0]-b[0]), b[1]+0.26*(a[1]-b[1]))
        sr = (b[0]+0.26*(c[0]-b[0]), b[1]+0.26*(c[1]-b[1]))
        lower = [(peak_x+segment*0.06,peak_y+0.065*h),
                 (peak_x,peak_y+0.045*h), (peak_x-segment*0.05,peak_y+0.075*h)]
        lower = [(max(left,min(right,qx)), max(peak_y,min(valleys[i],valleys[i+1],qy)))
                 for qx,qy in lower]
        parts.append(_background_part("poly", pts=[sl,b,sr]+lower,
                                      fill=(235,245,250), outline=None))
    layers.append({"factor":0.12,"period":w,"parts":parts})

    parts = [_background_hills(w,h,0.57,0.115,14,(65,115,145),rand),
             _background_hills(w,h,0.65,0.075,18,(55,105,125),rand)]
    layers.append({"factor":0.22,"period":w,"parts":parts})

    parts = [_background_hills(w,h,0.76,0.055,20,(45,105,90),rand)]
    count = max(12,min(42,int(w/32.0)))
    heights = [h*(0.76+rand(-0.055,0.055)) for unused in range(20)]
    heights.append(heights[0])
    spacing = w/float(count)
    for i in range(count):
        tx = (i+0.5)*spacing + rand(-0.20*spacing,0.20*spacing)
        pos = (tx % w)/w*20
        index = min(19,int(pos)); q = pos-index
        ground = heights[index]+(heights[index+1]-heights[index])*q+4
        _background_pine(parts,tx,ground,rand(35,85)*u,
                         ((40,95,85),(50,115,90),(45,105,80))[i%3])
    layers.append({"factor":0.36,"period":w,"parts":parts})

    parts = [_background_hills(w,h,0.89,0.045,16,(40,85,65),rand)]
    count = max(10,min(16,int(w/85.0)))
    heights = [h*(0.89+rand(-0.045,0.045)) for unused in range(16)]
    heights.append(heights[0])
    for i in range(count):
        tx = (i+0.5)*w/float(count)
        pos = (tx % w)/w*16; index = min(15,int(pos)); q = pos-index
        ground = heights[index]+(heights[index+1]-heights[index])*q
        _background_pine(parts,tx,ground,rand(60,125)*u,
                         ((30,75,60),(35,85,65))[i%2])
    layers.append({"factor":0.55,"period":w,"parts":parts})
    return layers


def _build_forest_background(width, height, seed):
    w, h = float(width), float(height)
    u = max(0.5, min(2.0, min(w/1280.0, h/720.0)))
    rand = _background_random(seed)
    layers = []

    parts = _background_gradient(w,h,(55,145,165),(195,230,175))
    x,y = 0.32*w,0.20*h
    radius = min(38*u,0.09*h,0.09*w)
    for rr,color in ((radius*1.6,(145,205,185)),
                     (radius*1.25,(205,235,180)),(radius,(255,240,175))):
        parts.append(_background_part("circle",x=x,y=y,r=rr,fill=color))
    layers.append({"factor":0.0,"period":None,"parts":parts})

    parts=[]
    for unused in range(3):
        _background_cloud(parts,rand(0,w),rand(0.12*h,0.32*h),
                          min(rand(140,240)*u,0.35*w),(190,225,210))
    parts.append(_background_hills(w,h,0.46,0.07,10,(110,175,155),rand))
    parts.append(_background_hills(w,h,0.55,0.06,13,(85,155,135),rand))
    layers.append({"factor":0.06,"period":w,"parts":parts})

    parts=[_background_hills(w,h,0.64,0.045,16,(65,135,115),rand)]
    count=max(18,min(48,int(w/27.0)))
    heights=[h*(0.64+rand(-0.045,0.045)) for unused in range(16)]; heights.append(heights[0])
    for i in range(count):
        tx=(i+0.5)*w/float(count); pos=(tx%w)/w*16
        index=min(15,int(pos)); q=pos-index
        ground=heights[index]+(heights[index+1]-heights[index])*q
        _background_pine(parts,tx,ground,rand(70,150)*u,
                         ((65,135,115),(70,145,120),(75,150,125))[i%3])
    layers.append({"factor":0.15,"period":w,"parts":parts})

    parts=[_background_hills(w,h,0.75,0.045,18,(45,115,90),rand)]
    count=max(12,min(30,int(w/42.0)))
    heights=[h*(0.75+rand(-0.045,0.045)) for unused in range(18)]; heights.append(heights[0])
    for i in range(count):
        tx=(i+0.5)*w/float(count); pos=(tx%w)/w*18
        index=min(17,int(pos)); q=pos-index
        ground=heights[index]+(heights[index+1]-heights[index])*q
        _background_pine(parts,tx,ground,rand(100,205)*u,
                         ((40,105,85),(45,120,90),(50,125,95))[i%3])
    layers.append({"factor":0.27,"period":w,"parts":parts})

    parts=[_background_hills(w,h,0.87,0.035,16,(45,100,65),rand)]
    count=max(3,min(7,int(w/180.0)))
    heights=[h*(0.87+rand(-0.035,0.035)) for unused in range(16)]; heights.append(heights[0])
    colors=((55,135,65),(65,145,70),(50,125,75))
    for i in range(count):
        tx=w*(i+0.5)/float(count); pos=(tx%w)/w*16
        index=min(15,int(pos)); q=pos-index
        ground=heights[index]+(heights[index+1]-heights[index])*q
        size=min(rand(145,245)*u,0.50*h,0.55*w)
        generated=tree(size=size,color=colors[i%3],seed=seed+100+i,
                       trunk=(95,70,45))
        parts.extend(_background_shift_parts(generated,tx,ground-size*0.44))
    layers.append({"factor":0.40,"period":w,"parts":parts})

    parts=[_background_hills(w,h,0.95,0.025,20,(30,75,50),rand)]
    count=max(4,min(9,int(w/140.0)))
    heights=[h*(0.95+rand(-0.025,0.025)) for unused in range(20)]; heights.append(heights[0])
    colors=((35,105,55),(45,115,60),(40,95,55))
    for i in range(count):
        tx=w*(i+0.5)/float(count); pos=(tx%w)/w*20
        index=min(19,int(pos)); q=pos-index
        ground=heights[index]+(heights[index+1]-heights[index])*q
        size=min(rand(65,120)*u,0.23*h,0.40*w)
        generated=bush(size=size,color=colors[i%3],seed=seed+200+i)
        parts.extend(_background_shift_parts(generated,tx,ground-size*0.18))
    layers.append({"factor":0.55,"period":w,"parts":parts})
    return layers


def _background_wave(w, h, base, amplitude, waves, phase, segments, color):
    points = [(w*i/float(segments), h*(base + amplitude*math.sin(
        waves*math.pi*(i/float(segments)) + phase)))
        for i in range(segments + 1)]
    points.extend([(w, h), (0, h)])
    return _background_part("poly", pts=points, fill=color, outline=None)


def _background_wave_y(w, h, base, amplitude, waves, phase, x):
    return h*(base + amplitude*math.sin(waves*math.pi*x/w + phase))


def _build_city_background(width, height, seed):
    w, h = float(width), float(height)
    u = max(0.5, min(2.0, min(w/1280.0, h/720.0)))
    rand = _background_random(seed)
    layers = []

    parts = []
    colors = ((30,35,85), (135,85,155), (255,155,105))
    for i in range(24):
        t = (i+0.5)/24.0
        if t < 0.55:
            a, b, q = colors[0], colors[1], t/0.55
        else:
            a, b, q = colors[1], colors[2], (t-0.55)/0.45
        color = tuple(int(a[c]+(b[c]-a[c])*q) for c in range(3))
        y0, y1 = int(h*i/24.0), int(h*(i+1)/24.0)
        parts.append(_background_part("rect", x=0, y=y0, w=w,
                                      h=max(1,y1-y0), fill=color))
    x, y = 0.72*w, 0.39*h
    radius = min(58*u,w*0.12,h*0.13)
    for rr, color in ((radius*1.25,(225,125,120)),
                      (radius,(255,190,115)),
                      (radius*0.91,(255,215,150))):
        parts.append(_background_part("circle", x=x, y=y, r=rr, fill=color))
    for unused in range(20):
        parts.append(_background_part("circle", x=rand(0,w), y=rand(0,h*0.28),
                                      r=1, fill=(195,185,225)))
    layers.append({"factor":0.0,"period":None,"parts":parts})

    parts = []
    count = max(12,min(32,int(w/42.0)))
    segment = w/count
    colors = ((95,75,125),(105,80,135),(110,85,140))
    for i in range(count):
        x, y = i*segment, rand(0.36*h,0.58*h)
        parts.append(_background_part("rect",x=x,y=y,w=segment+1,h=h-y,
                                      fill=colors[i%3]))
        if i%3 == 0:
            roof_w, roof_h = segment*0.4, rand(10,30)*u
            parts.append(_background_part("rect",x=x+(segment-roof_w)/2.0,
                         y=y-roof_h,w=roof_w,h=roof_h,fill=colors[i%3]))
    layers.append({"factor":0.08,"period":w,"parts":parts})

    parts = []
    count = max(8,min(18,int(w/75.0)))
    segment = w/count
    colors = ((55,55,95),(60,60,105),(70,65,110))
    lights = ((255,195,105),(225,185,145),(115,185,225))
    for i in range(count):
        x, y, bw = i*segment, rand(0.30*h,0.62*h), segment*0.90
        parts.append(_background_part("rect",x=x,y=y,w=bw,h=h-y,fill=colors[i%3]))
        parts.append(_background_part("rect",x=x+bw*0.80,y=y,w=bw*0.20,
                                      h=h-y,fill=(45,45,80)))
        parts.append(_background_part("rect",x=x,y=y,w=bw,h=3*u,fill=(105,100,145)))
        for row in range(7):
            wy = y+9*u+row*15*u
            for col in range(3):
                wx = x+bw*(0.14+col*0.29)
                ww, wh = bw*0.12, 7*u
                if wy >= y and wy+wh <= h and wx >= x and wx+ww <= x+bw:
                    if rand(0,1) < 0.45:
                        parts.append(_background_part("rect",x=wx,y=wy,w=ww,h=wh,
                                      fill=lights[(row+col)%3]))
        if i%4 == 0:
            ax = x+bw*0.5
            parts.append(_background_part("line",x1=ax,y1=y,x2=ax,y2=y-35*u,
                                          color=(40,40,70),width=2))
            parts.append(_background_part("circle",x=ax,y=y-35*u,r=2*u,
                                          fill=(255,65,75)))
    layers.append({"factor":0.17,"period":w,"parts":parts})

    parts = []
    count = max(5,min(10,int(w/130.0)))
    segment = w/count
    colors = ((35,40,70),(40,45,80),(45,45,75))
    lights = ((250,195,95),(95,185,220),(220,125,180))
    for i in range(count):
        x, y, bw = i*segment, rand(0.48*h,0.71*h), segment*0.94
        parts.append(_background_part("rect",x=x,y=y,w=bw,h=h-y,fill=colors[i%3]))
        parts.append(_background_part("rect",x=x,y=y,w=bw*0.06,h=h-y,fill=(70,70,105)))
        parts.append(_background_part("rect",x=x+bw*0.82,y=y,w=bw*0.18,
                                      h=h-y,fill=(25,30,55)))
        if i%3 == 0:
            roof_w, roof_h = bw*0.45, 16*u
            parts.append(_background_part("rect",x=x+(bw-roof_w)/2.0,y=y-roof_h,
                                          w=roof_w,h=roof_h,fill=colors[i%3]))
        if i%2 == 0:
            neon = ((65,205,235),(235,85,165))[(i//2)%2]
            parts.append(_background_part("line",x1=x,y1=y+3*u,x2=x+bw,y2=y+3*u,
                                          color=neon,width=2*u))
        for row in range(6):
            wy = y+10*u+row*18*u
            for col in range(4):
                wx, ww, wh = x+bw*(0.10+col*0.22), bw*0.10, 8*u
                if wy+wh <= h and wx+ww <= x+bw and rand(0,1) < 0.55:
                    parts.append(_background_part("rect",x=wx,y=wy,w=ww,h=wh,
                                      fill=lights[(row+col)%3]))
    layers.append({"factor":0.28,"period":w,"parts":parts})

    parts = []
    count = max(8,min(12,int(w/110.0)))
    segment = w/count
    tops = [rand(0.74*h,0.86*h) for unused in range(count)]
    points = [(0,tops[0])]
    for i in range(count):
        left, right = i*segment, (i+1)*segment
        points.extend([(left,tops[i]),(right,tops[i])])
        roof_w, roof_h = rand(20,35)*u, rand(10,20)*u
        rx = (i+0.5)*segment-roof_w/2.0
        parts.append(_background_part("rect",x=rx,y=tops[i]-roof_h,w=roof_w,
                                      h=roof_h,fill=(35,45,65)))
        for j in range(3):
            yy = tops[i]-roof_h+roof_h*(j+1)/4.0
            parts.append(_background_part("line",x1=rx+2*u,y1=yy,x2=rx+roof_w-2*u,
                                          y2=yy,color=(20,25,40),width=max(1,u)))
    points.extend([(w,tops[-1]),(w,h),(0,h)])
    parts.append(_background_part("poly",pts=points,fill=(25,30,50),outline=None))
    layers.append({"factor":0.40,"period":w,"parts":parts})

    parts = [_background_part("rect",x=0,y=h*0.94,w=w,h=h*0.06,fill=(18,23,38))]
    for i in range(6):
        x = w*(i+0.5)/6.0
        bw, bh = rand(5,14)*u, rand(20,65)*u
        top = h*0.94-bh
        parts.append(_background_part("rect",x=x-bw/2.0,y=top,w=bw,h=bh,fill=(18,23,38)))
        if i%2 == 0:
            parts.append(_background_part("line",x1=x-bw,y1=top+3*u,x2=x+bw,
                                          y2=top+3*u,color=(18,23,38),width=max(1,2*u)))
    layers.append({"factor":0.55,"period":w,"parts":parts})
    return layers


def _build_desert_background(width, height, seed):
    w, h = float(width), float(height)
    u = max(0.5, min(2.0, min(w/1280.0, h/720.0)))
    rand = _background_random(seed)
    layers = []

    parts = _background_gradient(w,h,(65,155,220),(255,220,150))
    x, y = 0.70*w, 0.22*h
    radius = min(48*u,w*0.11,h*0.12)
    for rr,color in ((radius*1.45,(255,220,145)),(radius*1.16,(255,235,165)),
                     (radius,(255,250,205))):
        parts.append(_background_part("circle",x=x,y=y,r=rr,fill=color))
    layers.append({"factor":0.0,"period":None,"parts":parts})

    parts = []
    for unused in range(3):
        _background_cloud(parts,rand(0,w),rand(0.08*h,0.28*h),
                          min(rand(100,190)*u,w*0.30),(245,235,205))
    parts.append(_background_hills(w,h,0.51,0.055,12,(210,155,115),rand))
    layers.append({"factor":0.06,"period":w,"parts":parts})

    parts = []
    segment = w/4.0
    for i in range(4):
        x = (i+0.5)*segment
        bw, top, bottom = segment*rand(0.60,0.95), rand(0.30*h,0.48*h), h*0.72
        pts = [(x-bw*.50,bottom),(x-bw*.34,top+(bottom-top)*.45),
               (x-bw*.25,top+(bottom-top)*.12),(x-bw*.21,top),
               (x+bw*.22,top),(x+bw*.26,top+(bottom-top)*.20),
               (x+bw*.38,top+(bottom-top)*.55),(x+bw*.50,bottom)]
        parts.append(_background_part("poly",pts=pts,fill=(185,100,65),outline=None))
        shade = [(x+bw*.08,top),(x+bw*.22,top),(x+bw*.26,top+(bottom-top)*.20),
                 (x+bw*.38,top+(bottom-top)*.55),(x+bw*.50,bottom),(x+bw*.15,bottom)]
        parts.append(_background_part("poly",pts=shade,fill=(145,75,55),outline=None))
        parts.append(_background_part("line",x1=x-bw*.21,y1=top,x2=x+bw*.22,y2=top,
                                      color=(245,165,100),width=3*u))
        for frac in (0.36,0.64):
            yy = top+(bottom-top)*frac
            parts.append(_background_part("line",x1=x-bw*.30,y1=yy,x2=x+bw*.32,
                                          y2=yy+rand(-2,2)*u,color=(205,125,75),width=2*u))
    layers.append({"factor":0.15,"period":w,"parts":parts})

    parts = []
    phase = rand(0,2*math.pi)
    parts.append(_background_wave(w,h,0.62,0.065,2,phase,40,(240,175,95)))
    phase = rand(0,2*math.pi)
    parts.append(_background_wave(w,h,0.70,0.055,4,phase,40,(225,150,75)))
    layers.append({"factor":0.25,"period":w,"parts":parts})

    parts = []
    phase = rand(0,2*math.pi)
    parts.append(_background_wave(w,h,0.82,0.045,4,phase,40,(220,140,65)))
    for i in range(5):
        x = w*(i+0.5)/5.0
        size = min(rand(65,145)*u,h*0.30,w*0.15)
        ground = _background_wave_y(w,h,0.82,0.045,4,phase,x)
        green = (45,125,75)
        parts.append(_background_part("rect",x=x-0.09*size,y=ground-size,w=0.18*size,
                                      h=size,fill=green))
        parts.append(_background_part("circle",x=x,y=ground-size,r=0.09*size,fill=green))
        for x1,y1,x2,y2,color,bw in (
                (x,ground-.42*size,x-.26*size,ground-.42*size,green,.14),
                (x-.26*size,ground-.42*size,x-.26*size,ground-.70*size,green,.14),
                (x,ground-.60*size,x+.25*size,ground-.60*size,(40,110,65),.13),
                (x+.25*size,ground-.60*size,x+.25*size,ground-.83*size,(40,110,65),.13),
                (x-.04*size,ground-.93*size,x-.04*size,ground-.07*size,(95,170,85),.035)):
            parts.append(_background_part("line",x1=x1,y1=y1,x2=x2,y2=y2,
                                          color=color,width=bw*size))
    for i in range(4):
        size = rand(30,65)*u
        x = w*(i+0.5)/4.0
        ground = _background_wave_y(w,h,0.82,0.045,4,phase,x)
        generated = rock(size=size,color=(165,95,60),seed=seed+300+i)
        parts.extend(_background_shift_parts(generated,x,ground-size*0.35))
    layers.append({"factor":0.38,"period":w,"parts":parts})

    parts = []
    phase = rand(0,2*math.pi)
    parts.append(_background_wave(w,h,0.93,0.035,6,phase,32,(195,115,55)))
    for i in range(32):
        x0, x1 = w*i/32.0, w*(i+1)/32.0
        y0 = _background_wave_y(w,h,0.93,0.035,6,phase,x0)
        y1 = _background_wave_y(w,h,0.93,0.035,6,phase,x1)
        parts.append(_background_part("line",x1=x0,y1=y0,x2=x1,y2=y1,
                                      color=(250,185,95),width=2*u))
    for i in range(12):
        x = rand(0,w)
        y = _background_wave_y(w,h,0.93,0.035,6,phase,x)
        size = rand(3,8)*u
        parts.append(_background_part("poly",pts=[(x-size,y),(x-size*.5,y-size*.5),
                    (x+size*.7,y-size*.35),(x+size,y)],fill=(155,90,50),outline=None))
    layers.append({"factor":0.55,"period":w,"parts":parts})
    return layers


def _build_ocean_background(width, height, seed):
    w, h = float(width), float(height)
    u = max(0.5, min(2.0, min(w/1280.0, h/720.0)))
    rand = _background_random(seed)
    layers = []

    parts = _background_gradient(w,h,(35,135,210),(170,235,250))
    x, y = 0.68*w, 0.19*h
    radius = min(42*u,w*0.10,h*0.11)
    for rr,color in ((radius*1.35,(175,225,245)),(radius*1.12,(255,240,185)),
                     (radius,(255,250,215))):
        parts.append(_background_part("circle",x=x,y=y,r=rr,fill=color))
    layers.append({"factor":0.0,"period":None,"parts":parts})

    parts = []
    for i in range(6):
        _background_cloud(parts,w*(i+0.5)/6.0,rand(0.08*h,0.34*h),
                          min(rand(100,220)*u,w*0.32),(240,250,255))
    layers.append({"factor":0.05,"period":w,"parts":parts})

    parts = [_background_part("rect",x=0,y=h*0.51,w=w,h=h*0.49,fill=(35,155,190)),
             _background_part("line",x1=0,y1=h*0.51,x2=w,y2=h*0.51,
                              color=(175,235,235),width=2*u)]
    for i in range(3):
        x, y = w*(i+0.5)/3.0, h*0.51
        size = min(rand(120,250)*u,w*0.32)
        pts = [(x-size*.5,y),(x-size*.32,y-size*.08),(x-size*.12,y-size*.13),
               (x+size*.10,y-size*.09),(x+size*.32,y-size*.06),(x+size*.5,y)]
        parts.append(_background_part("poly",pts=pts,fill=(65,145,120),outline=None))
        parts.append(_background_part("line",x1=x-size*.45,y1=y,x2=x+size*.45,y2=y,
                                      color=(235,205,135),width=4*u))
    layers.append({"factor":0.12,"period":w,"parts":parts})

    parts = []
    x, y = w*0.26, h*0.63
    size = min(320*u,w*0.48)
    pts = [(x-size*.50,y),(x-size*.32,y-size*.10),(x-size*.10,y-size*.14),
           (x+size*.25,y-size*.10),(x+size*.50,y),(x+size*.40,y+size*.03),
           (x-size*.40,y+size*.03)]
    parts.append(_background_part("poly",pts=pts,fill=(245,210,135),outline=None))
    for i,(dx,dy,rr,color) in enumerate(((-.25,-.11,.09,(45,135,80)),
            (-.08,-.14,.11,(65,160,85)),(.12,-.12,.10,(50,145,75)),
            (.30,-.09,.07,(45,135,80)))):
        parts.append(_background_part("circle",x=x+dx*size,y=y+dy*size,
                                      r=rr*size,fill=color))

    def palm(cx, cy, height, lean):
        topx, topy = cx+lean*height, cy-height
        width = 0.07*height
        trunk = [(cx-width/2,cy),(cx+width/2,cy),(topx+0.02*height,topy),
                 (topx-0.02*height,topy)]
        parts.append(_background_part("poly",pts=trunk,fill=(135,85,45),outline=None))
        for j,angle in enumerate((-165,-130,-70,-25,20,155)):
            radians = angle*math.pi/180.0
            length = height*(0.35+0.13*((j%3)/2.0))
            ex, ey = topx+length*math.cos(radians), topy+length*math.sin(radians)
            perp = radians+math.pi/2.0
            half = 0.05*height
            leaf = [(topx-half*math.cos(perp),topy-half*math.sin(perp)),
                    (topx+half*math.cos(perp),topy+half*math.sin(perp)),
                    (ex,ey)]
            colors = ((30,125,65),(55,155,70),(90,180,75))
            parts.append(_background_part("poly",pts=leaf,fill=colors[j%3],outline=None))
    palm(x-size*.17,y-size*.10,0.32*size,-0.10)
    palm(x+size*.20,y-size*.09,0.24*size,0.08)
    layers.append({"factor":0.23,"period":w,"parts":parts})

    parts = []
    phase = rand(0,2*math.pi)
    wave = _background_wave(w,h,0.72,0.018,8,phase,40,(20,135,175))
    parts.append(wave)
    for i in range(40):
        x0, x1 = w*i/40.0, w*(i+1)/40.0
        parts.append(_background_part("line",x1=x0,
            y1=_background_wave_y(w,h,0.72,0.018,8,phase,x0),x2=x1,
            y2=_background_wave_y(w,h,0.72,0.018,8,phase,x1),
            color=(100,210,220),width=2*u))
    for unused in range(18):
        x, y = rand(0,w), rand(0.74*h,0.87*h)
        parts.append(_background_part("line",x1=x,y1=y,x2=x+rand(8,38)*u,y2=y,
                                      color=(110,210,225),width=1.5*u))
    layers.append({"factor":0.36,"period":w,"parts":parts})

    parts = []
    phase = rand(0,2*math.pi)
    parts.append(_background_wave(w,h,0.88,0.025,10,phase,48,(15,105,155)))
    for i in range(48):
        x0,x1=w*i/48.0,w*(i+1)/48.0
        parts.append(_background_part("line",x1=x0,
            y1=_background_wave_y(w,h,0.88,0.025,10,phase,x0),x2=x1,
            y2=_background_wave_y(w,h,0.88,0.025,10,phase,x1),
            color=(65,185,210),width=3*u))
    phase2 = rand(0,2*math.pi)
    parts.append(_background_wave(w,h,0.96,0.015,12,phase2,48,(15,90,140)))
    for unused in range(12):
        x, y = rand(0,w), rand(0.89*h,0.99*h)
        parts.append(_background_part("line",x1=x,y1=y,x2=x+rand(15,55)*u,y2=y,
                                      color=(85,195,215),width=2*u))
    layers.append({"factor":0.55,"period":w,"parts":parts})
    return layers


def _build_background(name, width, height, seed):
    if name == "space":
        return _build_space_background(width, height, seed)
    if name == "mountains":
        return _build_mountains_background(width, height, seed)
    if name == "forest":
        return _build_forest_background(width, height, seed)
    if name == "city":
        return _build_city_background(width, height, seed)
    if name == "desert":
        return _build_desert_background(width, height, seed)
    if name == "ocean":
        return _build_ocean_background(width, height, seed)
    raise ValueError("unknown background: %s" % name)


def _background_part_visible(part, offset, width, height):
    t = part.get("t")
    if t == "rect":
        left, top = part["x"] + offset, part["y"]
        right, bottom = left + part["w"], top + part["h"]
    elif t == "circle":
        left, top = part["x"] + offset - part["r"], part["y"] - part["r"]
        right, bottom = left + 2*part["r"], top + 2*part["r"]
    elif t == "line":
        left = min(part["x1"], part["x2"]) + offset - part.get("width", 1)
        right = max(part["x1"], part["x2"]) + offset + part.get("width", 1)
        top, bottom = min(part["y1"],part["y2"]), max(part["y1"],part["y2"])
    elif t == "poly":
        xs = [point[0] for point in part["pts"]]
        ys = [point[1] for point in part["pts"]]
        left, right = min(xs) + offset, max(xs) + offset
        top, bottom = min(ys), max(ys)
    else:
        return False
    return right >= 0 and left <= width and bottom >= 0 and top <= height


def _draw_background_part(screen, part, offset):
    if pygame is None:
        return
    t = part.get("t")
    try:
        if t == "rect":
            rect = pygame.Rect(int(part["x"]+offset), int(part["y"]),
                               max(1,int(part["w"])), max(1,int(part["h"])))
            pygame.draw.rect(screen, _col(part.get("fill")), rect, 0)
        elif t == "circle":
            pygame.draw.circle(screen, _col(part.get("fill")),
                               (int(part["x"]+offset),int(part["y"])),
                               max(1,int(part["r"])), 0)
        elif t == "line":
            pygame.draw.line(screen, _col(part.get("color")),
                             (int(part["x1"]+offset),int(part["y1"])),
                             (int(part["x2"]+offset),int(part["y2"])),
                             max(1,int(part.get("width",1))))
        elif t == "poly":
            points = [(int(x+offset),int(y)) for x,y in part.get("pts",[])]
            if len(points) >= 3:
                pygame.draw.polygon(screen, _col(part.get("fill")), points, 0)
    except Exception:
        pass


def _draw_background(screen, ctx):
    spec = ctx.background_spec
    if spec is None:
        return
    width, height = screen.get_size()
    size = (width, height)
    if ctx.background_layers is None or ctx.background_size != size:
        ctx.background_layers = _build_background(spec["name"], width, height,
                                                  spec["seed"])
        ctx.background_size = size
    for layer in ctx.background_layers:
        period = layer["period"]
        if period is None:
            offsets = (0.0,)
        else:
            factor = layer["factor"]
            if not ctx.camera_enabled or not spec["parallax"]:
                offset = 0.0
            else:
                camera_dx = ctx.camera_x - ctx.window[0] / 2.0
                offset = -(camera_dx * factor) % period
            offsets = (offset-period, offset, offset+period)
        for part in layer["parts"]:
            for offset in offsets:
                if _background_part_visible(part, offset, width, height):
                    _draw_background_part(screen, part, offset)

def tree(size=96, color=(65,160,75), seed=0, trunk=(125,85,50)):
    s, parts = _scaled_parts(size)
    bark=_dark(trunk); leaf_light=_light(color); leaf_dark=_dark(color)
    value=_seed_value(seed); z=0
    _poly(parts,[(-9,47),(-8,14),(-24,-4),(-20,-8),(-5,5),(0,-12),(4,5),(21,-12),(25,-7),(8,15),(9,47)],trunk,s,z); z+=1
    _line(parts,-5,37,-4,12,bark,3,s,z); z+=1
    _line(parts,5,37,4,13,bark,2,s,z); z+=1
    # Seed varies crown-cluster placement deterministically without shared state.
    offsets=[(-24,-18),(-10,-29),(11,-28),(26,-16),(-20,1),(0,-6),(20,2),(-7,18),(12,17)]
    for i,(x,y) in enumerate(offsets):
        jitter=((value*(i+3)+i*7)%7)-3
        xx=x+jitter
        yy=y+(((value+i*5)%5)-2)
        radius=17+((value+i*3)%5)-2
        _circle(parts,xx,yy,radius,leaf_dark,s,z); z+=1
        _circle(parts,xx-2,yy-3,max(1,radius-3),color,s,z); z+=1
        _poly(parts,[(xx-radius*.65,yy-2),(xx-3,yy-radius*.75),(xx+4,yy-5),(xx-7,yy+1)],leaf_light,s,z); z+=1
    return parts

def rock(size=48, color=(135,145,155), seed=0):
    s, parts = _scaled_parts(size)
    k=(40,37,38); d=_dark(color); l=_light(color); d2=_dark(d)
    value=_seed_value(seed)
    base=[(-44,24),(-39,-6),(-24,-29),(-5,-43),(19,-37),(42,-16),(46,14),(30,37),(-4,44),(-31,38)]
    pts=[]
    for i,(x,y) in enumerate(base):
        delta=(value*(i+2)+i*19)%9-4
        pts.append((x+delta,y+((value+i*7)%7-3)))
    z=0
    _poly(parts,pts,d2,s,z,k,2); z+=1
    _poly(parts,[(x*.93,y*.91-2) for x,y in pts],color,s,z); z+=1
    _poly(parts,[(-40,-5),(-23,-28),(-5,-39),(3,-20),(-13,-6)],l,s,z); z+=1
    _poly(parts,[(-5,-39),(18,-33),(39,-14),(13,-11),(3,-20)],_light(l),s,z); z+=1
    _poly(parts,[(-13,-6),(3,-20),(13,-11),(8,14),(-9,31),(-29,27)],d,s,z); z+=1
    _poly(parts,[(13,-11),(39,-14),(43,13),(27,32),(8,14)],color,s,z); z+=1
    _poly(parts,[(-29,27),(-9,31),(8,14),(27,32),(-4,40),(-31,35)],d2,s,z); z+=1
    return parts

def cloud(size=96, color=(235,245,255)):
    s, parts = _scaled_parts(size)
    d=_dark(color); l=_light(color); l2=_light(l)
    z=0
    _poly(parts,[(-43,13),(-48,5),(-46,-5),(-39,-12),(-29,-14),(-24,-25),(-14,-32),(-2,-33),(8,-29),(14,-19),(23,-23),(34,-20),(41,-12),(43,-3),(48,1),(50,9),(46,17),(39,21),(-39,21),(-47,18)],d,s,z); z+=1
    _poly(parts,[(-43,8),(-45,1),(-41,-6),(-34,-9),(-26,-8),(-23,-19),(-16,-25),(-7,-27),(1,-24),(7,-17),(9,-8),(14,-12),(21,-16),(29,-15),(36,-10),(39,-2),(37,5),(43,8),(44,13),(39,16),(-39,16),(-44,14)],color,s,z); z+=1
    _poly(parts,[(-39,4),(-40,0),(-36,-5),(-29,-6),(-24,-3),(-21,-14),(-15,-20),(-7,-22),(0,-19),(4,-12),(5,-4),(-3,-1),(-14,0),(-20,5)],l,s,z); z+=1
    _poly(parts,[(11,-7),(15,-13),(22,-16),(29,-14),(34,-9),(35,-4),(28,-7),(21,-8),(16,-3)],l2,s,z); z+=1
    _poly(parts,[(-35,10),(-13,12),(4,10),(24,12),(39,10),(37,15),(-37,15)],d,s,z)
    return parts

def bush(size=48, color=(65,155,75), seed=0):
    s, parts = _scaled_parts(size)
    d=_dark(color); l=_light(color); value=_seed_value(seed); z=0
    _poly(parts,[(-42,24),(-46,12),(-42,1),(-33,-4),(-29,-17),(-19,-25),(-7,-24),(0,-34),(12,-32),(21,-24),(25,-14),(36,-13),(44,-4),(46,9),(42,22),(32,30),(-31,30)],d,s,z); z+=1
    clusters=[(-32,9,15),(-19,-7,18),(-3,-14,19),(16,-10,18),(32,3,15),(-18,13,16),(3,9,19),(23,14,16)]
    for i,(x,y,radius) in enumerate(clusters):
        dx=(value*(i+4)+i*11)%9-4
        dy=(value*(i+2)+i*5)%7-3
        rr=radius+((value+i)%5)-2
        _circle(parts,x+dx,y+dy,rr,color,s,z); z+=1
        _poly(parts,[(x+dx-rr*.65,y+dy-2),(x+dx-4,y+dy-rr*.72),(x+dx+5,y+dy-rr*.45),(x+dx+1,y+dy-3)],l,s,z); z+=1
        _poly(parts,[(x+dx+3,y+dy+rr*.2),(x+dx+rr*.7,y+dy+2),(x+dx+rr*.45,y+dy+rr*.65),(x+dx+1,y+dy+rr*.55)],d,s,z); z+=1
    return parts

# ---------- procedural world and object generators ----------

def crate(size=64, color=(165,105,55)):
    s, parts = _scaled_parts(size)
    k=(40,35,40); m=(120,135,150); mh=(185,200,215); md=(70,80,95)
    d=_dark(color); d2=_dark(d); l1=_light(color); l2=_light(l1); z=0
    _rect(parts,-47,-47,94,94,d,s,z,k,3); z+=1
    for i in range(5):
        x=-40+i*16
        _rect(parts,x,-40,15,80,l1 if i%2==0 else color,s,z); z+=1
        _line(parts,x+2,-37,x+2,37,l2,1.5,s,z); z+=1
    for x1,y1,x2,y2 in ((-34,-21,-32,7),(-12,10,-10,28),(22,-30,24,-8)):
        _line(parts,x1,y1,x2,y2,d,1.5,s,z); z+=1
    for x1,y1,x2,y2,hx1,hy1,hx2,hy2 in (
            (-36,-36,36,36,-36,-38,36,34),
            (-36,36,36,-36,-36,34,36,-38)):
        _line(parts,x1,y1,x2,y2,d2,14,s,z); z+=1
        _line(parts,x1,y1,x2,y2,color,10,s,z); z+=1
        _line(parts,hx1,hy1,hx2,hy2,l1,2,s,z); z+=1
    _rect(parts,-46,-46,92,10,l1,s,z,k,2); z+=1
    _rect(parts,-46,36,92,10,d,s,z,k,2); z+=1
    _rect(parts,-46,-36,10,72,color,s,z,k,2); z+=1
    _rect(parts,36,-36,10,72,color,s,z,k,2); z+=1
    for x in (-46,32):
        for y in (-46,32):
            _rect(parts,x,y,14,14,m,s,z,k,2); z+=1
            _circle(parts,x+7,y+7,3,md,s,z); z+=1
            _circle(parts,x+6,y+6,1.5,mh,s,z); z+=1
    return parts

def barrel(size=64, color=(145,85,40)):
    s, parts = _scaled_parts(size)
    k=(40,35,40); m=(120,135,150); mh=(185,200,215); md=(70,80,95)
    d=_dark(color); d2=_dark(d); l1=_light(color); z=0
    _poly(parts,[(-27,-46),(27,-46),(34,-30),(38,-8),(38,8),(34,30),
                 (27,46),(-27,46),(-34,30),(-38,8),(-38,-8),(-34,-30)],color,s,z,k,3); z+=1
    _poly(parts,[(18,-43),(26,-43),(32,-28),(36,-7),(36,7),(32,28),
                 (26,43),(18,43),(23,19),(24,-19)],d,s,z); z+=1
    _poly(parts,[(-24,-40),(-16,-42),(-21,-18),(-22,18),(-16,42),
                 (-24,40),(-30,20),(-31,-20)],l1,s,z); z+=1
    for x in (-20,-7,7,20):
        _line(parts,x,-43,x*1.25,0,d,2,s,z); z+=1
        _line(parts,x*1.25,0,x,43,d,2,s,z); z+=1
    for y in (-32,24):
        _rect(parts,-35,y,70,8,md,s,z,k,2); z+=1
        _rect(parts,-34,y+1,68,4,m,s,z); z+=1
        _rect(parts,-29,y+1,18,2,mh,s,z); z+=1
        _circle(parts,-25,y+4,2,md,s,z); z+=1
        _circle(parts,25,y+4,2,md,s,z); z+=1
    _rect(parts,-39,-4,78,8,md,s,z,k,2); z+=1
    _rect(parts,-38,-3,76,4,m,s,z); z+=1
    _rect(parts,-32,-3,20,2,mh,s,z); z+=1
    _rect(parts,-28,-47,56,5,d2,s,z); z+=1
    _rect(parts,-28,42,56,5,d2,s,z)
    return parts

def platform(width=160, height=40, color=(145,95,55), top=(85,175,65)):
    w=float(width); h=float(height)
    if w<=0 or h<=0: raise ValueError("width and height must be positive")
    x=-w/2.0; y=-h/2.0; grass=min(h*.30,14.0); edge=min(h*.10,4.0)
    d=_dark(color); light_top=_light(top); l1=_light(color); parts=[]; z=0
    _rect(parts,x,y,w,h,color,1.0,z); z+=1
    _rect(parts,x,y+h-edge,w,edge,d,1.0,z); z+=1
    _rect(parts,x,y+grass,w,edge,d,1.0,z); z+=1
    _rect(parts,x,y,w,grass,top,1.0,z); z+=1
    _rect(parts,x,y,w,grass*.28,light_top,1.0,z); z+=1
    n=max(1,min(48,int(w/18.0))); segment=w/n
    for i in range(n):
        sx=x+i*segment; depth=grass*(.45 if i%2==0 else .75)
        _poly(parts,[(sx,y+grass*.75),(sx+segment*.35,y+grass+depth),
                     (sx+segment*.7,y+grass*.75)],top,1.0,z); z+=1
    if w>=32 and h>=24:
        n=min(16,int(w/35.0))
        if n>0:
            for i in range(n):
                px=x+(i+.5)*w/n
                py=y+h*(.65 if i%2==0 else .75)
                r=min(3.0,h*.06)
                _circle(parts,px,py,r,d,1.0,z); z+=1
                _circle(parts,px-r*.25,py-r*.25,r*.55,l1,1.0,z); z+=1
    return parts

def ladder(width=32, height=128, color=(165,105,55)):
    w=float(width); h=float(height)
    if w<=0 or h<=0: raise ValueError("width and height must be positive")
    x=-w/2.0; y=-h/2.0; rail=min(w*.20,8.0); rung=min(w*.15,h*.10,6.0)
    d=_dark(color); l1=_light(color); md=(70,80,95); parts=[]; z=0
    for rx in (x,x+w-rail):
        _rect(parts,rx,y,rail,h,d,1.0,z); z+=1
        _rect(parts,rx,y,rail*.75,h,color,1.0,z); z+=1
        _rect(parts,rx,y,rail*.20,h,l1,1.0,z); z+=1
    n=max(1,min(64,int(h/20.0))); gap=h/float(n+1)
    for i in range(1,n+1):
        ry=y+i*gap-rung/2.0
        _rect(parts,x+rail*.5,ry,w-rail,rung,d,1.0,z); z+=1
        _rect(parts,x+rail*.5,ry,w-rail,rung*.65,color,1.0,z); z+=1
        _rect(parts,x+rail*.5,ry,w-rail,rung*.20,l1,1.0,z); z+=1
        if w>=20:
            radius=min(1.5,rung*.25)
            _circle(parts,x+rail*.75,ry+rung*.5,radius,md,1.0,z); z+=1
            _circle(parts,x+w-rail*.75,ry+rung*.5,radius,md,1.0,z); z+=1
    return parts

def door(size=80, color=(145,85,45), opened=False):
    s, parts = _scaled_parts(size)
    k=(40,35,40); black=(25,25,35); md=(70,80,95); m=(120,135,150); mh=(185,200,215)
    g=(245,185,45); gh=(255,225,120); gd=(160,105,25)
    d2=_dark(_dark(color)); l1=_light(color); z=0
    _rect(parts,-34,-48,68,96,d2,s,z,k,2); z+=1
    _rect(parts,-32,-46,8,92,color,s,z); z+=1
    _rect(parts,24,-46,8,92,color,s,z); z+=1
    _rect(parts,-32,-46,64,9,l1,s,z); z+=1
    _rect(parts,-32,40,64,6,_dark(color),s,z); z+=1
    _rect(parts,-24,-37,48,77,black,s,z); z+=1
    if opened:
        _rect(parts,-21,-33,42,70,(40,45,65),s,z); z+=1
        _poly(parts,[(-24,-37),(-8,-30),(-8,33),(-24,40)],color,s,z,k,2); z+=1
        _line(parts,-19,-31,-19,34,l1,2,s,z); z+=1
        _line(parts,-13,-29,-13,31,_dark(color),2,s,z); z+=1
        _circle(parts,-12,2,2.5,g,s,z); z+=1
        _rect(parts,-23,36,46,4,m,s,z)
    else:
        _rect(parts,-23,-36,46,75,color,s,z,k,2); z+=1
        for xx in (-14,-5,4,13):
            _line(parts,xx,-34,xx,37,_dark(color),1.5,s,z); z+=1
        _rect(parts,-21,-32,42,5,l1,s,z); z+=1
        _rect(parts,-21,31,42,5,_dark(color),s,z); z+=1
        _rect(parts,-23,-24,14,5,md,s,z); z+=1
        _rect(parts,-23,21,14,5,md,s,z); z+=1
        _circle(parts,-18,-21.5,1.5,mh,s,z); z+=1
        _circle(parts,-18,23.5,1.5,mh,s,z); z+=1
        _rect(parts,11,-3,7,13,gd,s,z); z+=1
        _circle(parts,14,1,4,g,s,z); z+=1
        _circle(parts,13,0,1.5,gh,s,z)
    return parts

def chest(size=64, color=(155,85,35), opened=False):
    s, parts = _scaled_parts(size)
    k=(40,35,40); black=(25,25,35); g=(245,185,45); gh=(255,225,120); gd=(160,105,25)
    d=_dark(color); d2=_dark(d); l1=_light(color); z=0
    if opened:
        _poly(parts,[(-43,-4),(-43,-38),(-34,-47),(34,-47),(43,-38),(43,-4)],d,s,z,k,3); z+=1
        _rect(parts,-37,-39,74,31,d2,s,z); z+=1
        _rect(parts,-32,-36,64,25,color,s,z); z+=1
        _rect(parts,-32,-44,7,39,g,s,z); z+=1
        _rect(parts,25,-44,7,39,g,s,z); z+=1
        _rect(parts,-40,-12,80,18,black,s,z); z+=1
        for xx,yy in ((-31,-8),(-19,-12),(-7,-8),(5,-13),(17,-9),(29,-12),
                      (-12,-19),(1,-22),(14,-18)):
            _circle(parts,xx,yy,7,gd,s,z); z+=1
            _circle(parts,xx,yy-1,6,g,s,z); z+=1
            _circle(parts,xx-2,yy-3,2,gh,s,z); z+=1
    else:
        _poly(parts,[(-44,-3),(-44,-18),(-37,-28),(-24,-33),(24,-33),(37,-28),(44,-18),(44,-3)],color,s,z,k,3); z+=1
        _rect(parts,-40,-20,80,6,l1,s,z); z+=1
        _rect(parts,-43,-9,86,6,d,s,z); z+=1
        _rect(parts,-32,-29,8,26,g,s,z); z+=1
        _rect(parts,24,-29,8,26,g,s,z); z+=1
    _rect(parts,-44,-3,88,40,color,s,z,k,3); z+=1
    _rect(parts,-41,1,82,5,l1,s,z); z+=1
    _rect(parts,-41,29,82,6,d,s,z); z+=1
    _line(parts,-40,13,40,13,d,1.5,s,z); z+=1
    _line(parts,-40,23,40,23,d,1.5,s,z); z+=1
    for xx in (-32,24):
        _rect(parts,xx,-3,8,39,gd,s,z); z+=1
        _rect(parts,xx+1,-3,5,37,g,s,z); z+=1
        _circle(parts,xx+4,4,1.5,(255,225,120),s,z); z+=1
        _circle(parts,xx+4,29,1.5,(255,225,120),s,z); z+=1
    _rect(parts,-9,-5,18,19,gd,s,z,k,2); z+=1
    _rect(parts,-7,-4,14,15,g,s,z); z+=1
    _circle(parts,0,1,3,black,s,z); z+=1
    _rect(parts,-1.5,2,3,6,black,s,z)
    return parts

def flag(size=80, color=(235,55,65)):
    s, parts = _scaled_parts(size)
    md=(70,80,95); mh=(185,200,215); g=(245,185,45); gh=(255,225,120)
    w=(245,250,255); d=_dark(color); l1=_light(color); z=0
    _rect(parts,-28,-43,5,87,md,s,z); z+=1
    _rect(parts,-28,-43,2,87,mh,s,z); z+=1
    parts.append(P_CIRCLE(-25.5*s,-45*s,4*s,fill=g,outline=(40,35,40),
                          width=max(1.0,2*s),z=z,anchor="center")); z+=1
    _circle(parts,-27,-46,1.5,gh,s,z); z+=1
    _rect(parts,-38,42,25,6,md,s,z,(40,35,40),2); z+=1
    _rect(parts,-34,38,17,5,(120,135,150),s,z); z+=1
    _poly(parts,[(-23,-39),(-8,-42),(8,-37),(24,-39),(42,-33),(35,-20),
                 (43,-8),(25,-11),(9,-9),(-6,-14),(-23,-11)],color,s,z,(40,35,40),2); z+=1
    _poly(parts,[(6,-37),(13,-35),(15,-11),(9,-9),(5,-12)],d,s,z); z+=1
    _poly(parts,[(-21,-36),(-8,-39),(3,-36),(3,-30),(-8,-33),(-21,-30)],l1,s,z); z+=1
    _poly(parts,[(-14,-29),(-4,-31),(3,-28),(3,-19),(-5,-22),(-14,-20)],w,s,z)
    return parts

def bullet(size=16, color=(65,225,255)):
    s, parts = _scaled_parts(size)
    d=_dark(color); d2=_dark(d); l1=_light(color); l2=_light(l1); w=(250,255,255)
    z=0
    _poly(parts,[(-19,-11),(-13,15),(-5,35),(0,49),(5,35),(13,15),(19,-11)],d2,s,z); z+=1
    _poly(parts,[(-14,-10),(-9,14),(0,39),(9,14),(14,-10)],d,s,z); z+=1
    _poly(parts,[(-9,-12),(-6,8),(0,28),(6,8),(9,-12)],color,s,z); z+=1
    _circle(parts,0,-22,23,d,s,z); z+=1
    _circle(parts,0,-23,19,color,s,z); z+=1
    _circle(parts,0,-24,14,l1,s,z); z+=1
    _circle(parts,0,-25,9,l2,s,z); z+=1
    _circle(parts,-2,-27,6,w,s,z); z+=1
    _poly(parts,[(-5,-21),(5,-21),(4,0),(0,17),(-4,0)],l2,s,z); z+=1
    _line(parts,0,-24,0,7,w,3,s,z)
    return parts

def missile(size=40, color=(215,225,240), accent=(235,65,55), thrust=True):
    s, parts = _scaled_parts(size)
    m=(125,145,165); k=(25,35,55); la=_light(accent); d=_dark(accent)
    z=0
    if thrust:
        _poly(parts,[(-8,26),(8,26),(10,33),(5,38),(0,50),(-5,38),(-10,33)],(230,65,25),s,z); z+=1
        _poly(parts,[(-6,27),(6,27),(4,36),(0,44),(-4,36)],(255,165,35),s,z); z+=1
        _poly(parts,[(-3,27),(3,27),(0,38)],(255,245,170),s,z); z+=1
    fin=[(-8,4),(-20,21),(-20,32),(-8,25)]
    _poly(parts,fin,accent,s,z,k,2); z+=1
    _poly(parts,_mirror(fin),accent,s,z,k,2); z+=1
    _poly(parts,[(-10,10),(-17,22),(-17,26),(-10,22)],la,s,z); z+=1
    _rect(parts,-9,21,18,8,m,s,z,k,2); z+=1
    _rect(parts,-7,25,14,4,k,s,z); z+=1
    _poly(parts,[(-10,-27),(10,-27),(10,17),(7,24),(-7,24),(-10,17)],color,s,z,k,2); z+=1
    _rect(parts,-8,-25,4,42,_light(color),s,z); z+=1
    _rect(parts,6,-25,3,42,_dark(color),s,z); z+=1
    _poly(parts,[(0,-50),(6,-41),(10,-27),(-10,-27),(-6,-41)],accent,s,z,k,2); z+=1
    _poly(parts,[(0,-46),(-1,-30),(-7,-30),(-4,-40)],la,s,z); z+=1
    _rect(parts,-10,-21,20,5,accent,s,z); z+=1
    _rect(parts,-10,-13,20,3,d,s,z); z+=1
    front=[(-9,-8),(-15,0),(-15,6),(-9,3)]
    _poly(parts,front,m,s,z,k,2); z+=1
    _poly(parts,_mirror(front),m,s,z,k,2); z+=1
    _rect(parts,-3,0,6,12,d,s,z); z+=1
    _rect(parts,-1,1,2,8,_light(_light(color)),s,z)
    return parts

def shield(size=96, color=(65,195,255)):
    s, parts = _scaled_parts(size)
    d=_dark(color); l1=_light(color); l2=_light(l1); w=(250,255,255)
    z=0
    for radius, outline, width in ((48,d,2),(44,color,2),(39,d,1)):
        parts.append(P_CIRCLE(0,0,radius*s,fill=None,outline=outline,
                              width=max(1.0,width*s),z=z,anchor="center")); z+=1
    for i in range(6):
        start=i*60+6; end=i*60+50; radius=46
        previous=None
        for j in range(6):
            angle=(start+(end-start)*j/5.0)*math.pi/180.0
            point=(math.cos(angle)*radius,math.sin(angle)*radius)
            if previous is not None:
                _line(parts,previous[0],previous[1],point[0],point[1],l1,3,s,z); z+=1
            previous=point
    for i in range(6):
        angle=(i*60+58)*math.pi/180.0
        x=math.cos(angle)*44; y=math.sin(angle)*44
        _circle(parts,x,y,4,d,s,z); z+=1
        _circle(parts,x,y,2.8,l2,s,z); z+=1
        _circle(parts,x-0.7,y-0.7,1.3,w,s,z); z+=1
    start=205; end=250; radius=41; previous=None
    for j in range(6):
        angle=(start+(end-start)*j/5.0)*math.pi/180.0
        point=(math.cos(angle)*radius,math.sin(angle)*radius)
        if previous is not None:
            _line(parts,previous[0],previous[1],point[0],point[1],l2,2,s,z); z+=1
        previous=point
    return parts
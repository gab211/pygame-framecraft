"""
frameCraft 

A lightweight educational game framework using a pygame-compatible API.

frameCraft can run in two modes:

1. Hosted mode:
   A host such as CodeRoom pygame-light owns the main loop and calls
   FC_BOOT(), FC_STEP(events, dt), and FC_DRAW(screen).

2. Standalone mode:
   Standard CPython + pygame can run the same game code through START().

The public game DSL is shared between both environments. Support for individual
pygame features and asset formats may vary by host.
"""

# Python 2 / 3 compatibility
import math

try:
    basestring
except NameError:
    basestring = str

try:
    import pygame
except Exception:
    pygame = None

try:
    import frameCraftGFX as gfx
except Exception:
    gfx = None

try:
    import frameCraftUI as ui
except Exception:
    ui = None

# ------------------------
# Utilities
# ------------------------

def _clamp(v, a, b):
    if v < a: return a
    if v > b: return b
    return v

def _is_list(x):
    return isinstance(x, (list, tuple))

def _lower(s):
    try:
        return s.lower()
    except Exception:
        return s

def _safe_int(x, default=0):
    try:
        return int(x)
    except Exception:
        return default

def _safe_float(x, default=0.0):
    try:
        return float(x)
    except Exception:
        return float(default)

def _dbg(msg):
    # möglichst harmlos: print nur kurz
    try:
        print("[frameCraft][DBG] " + str(msg))
    except Exception:
        pass

# ------------------------
# Data Structures
# ------------------------

class Entity(object):
    __slots__ = (
        "name","tag",
        "x","y","vx","vy",
        "w","h",
        "alive",
        "solid","trigger",
        "sprite","sprite_center",
        "space",      # "px" or "tile"
        "grid_cd","grid_t",
        "data"
    )

    def __init__(self, name, x=0, y=0, tag=""):
        self.name = name
        self.tag = tag
        self.x = x
        self.y = y
        self.vx = 0.0
        self.vy = 0.0
        self.w = 0
        self.h = 0
        self.alive = True
        self.solid = False
        self.trigger = False
        self.sprite = None
        self.sprite_center = True
        self.space = "px"
        self.grid_cd = 0.12
        self.grid_t = 0.0
        self.data = {}


class Zone(object):
    __slots__ = ("name","rect","tag","trigger")
    def __init__(self, name, rect, tag, trigger):
        self.name = name
        self.rect = rect
        self.tag = tag
        self.trigger = trigger


class VirtualButton(object):
    __slots__ = ("name","action","rect","label","style","visible","enabled","is_down")
    def __init__(self, name, action, rect, label, style=None, visible=True):
        self.name = name
        self.action = action
        self.rect = rect
        self.label = label
        self.style = style or {}
        self.visible = visible
        self.enabled = True
        self.is_down = False


class TimerEvent(object):
    __slots__ = ("every","t","fn")
    def __init__(self, every, fn):
        self.every = float(every)
        self.t = 0.0
        self.fn = fn


class GridBoard(object):
    def __init__(self, w, h, default=0):
        self.w = int(w)
        self.h = int(h)
        self.default = default
        self.cells = [[default for _ in range(self.w)] for __ in range(self.h)]
        self.tile_defs = None
        self.tileset = None
        self.tile_visible = False
        self.tile_graphics = {}
        self.tile_graphics_size = None

    def in_bounds(self, x, y):
        return (0 <= x < self.w) and (0 <= y < self.h)

    def get(self, x, y, default=None):
        if default is None: default = self.default
        if not self.in_bounds(x,y): return default
        return self.cells[y][x]

    def set(self, x, y, v):
        if self.in_bounds(x,y):
            self.cells[y][x] = v

    def fill(self, v):
        for y in range(self.h):
            row = self.cells[y]
            for x in range(self.w):
                row[x] = v


# ------------------------
# Context (runtime state)
# ------------------------

class FrameCraftContext(object):
    def __init__(self):
        # config
        self.title = "frameCraft"
        self.window = (800,600)
        self.fps = 60
        self.tile = 32
        self.bg = (16,16,16)
        self.background_spec = None
        self.background_layers = None
        self.background_size = None
        self.debug = False
        self.asset_resolver = None
        self.audio_volume = 0.7
        self.audio_muted = False
        self.sound_sequences = {}

        # camera
        self.camera_enabled = False
        self.camera_x = 0.0
        self.camera_y = 0.0
        self.camera_zoom = 1.0
        self.camera_bounds = None
        self.camera_follow_name = None
        self.camera_follow_smooth = 0.0
        self.camera_follow_deadzone = (0.0, 0.0)
        self.camera_follow_offset = (0.0, 0.0)
        self.camera_follow_axis = "both"
        self.camera_shake_strength = 0.0
        self.camera_shake_duration = 0.0
        self.camera_shake_elapsed = 0.0
        self.camera_shake_x = 0.0
        self.camera_shake_y = 0.0
        self.camera_zoom_start = 1.0
        self.camera_zoom_target = 1.0
        self.camera_zoom_duration = 0.0
        self.camera_zoom_elapsed = 0.0

        # runtime
        self.scene = "main"
        self.vars = {}      # arbitrary user state variables
        self.time = 0.0
        self.dt = 0.016
        self.running = True
        self.paused = False
        self.pause_rules = []
        self.globals = {}
        self.scene_generation = 0
        self.transition = None
        self.flash = None

        # world
        self.entities = {}  # name -> Entity
        self.animations = {}
        self.frame_animations = {}
        self.tags = {}      # tag -> set(names)
        self.zones = {}     # name -> Zone
        self.rules = []     # fn(ctx)
        self.collisions = []# (tagA, tagB, handler)
        self.timers = []    # TimerEvent
        self.tile_handlers = []
        self.tile_contacts = {}
        self.scheduled = {}
        self.schedule_next_id = 1
        self.boards = {}    # name -> GridBoard
        self._tilemap_order = []
        self.vbuttons = []  # VirtualButton
        self.fn = {}        # name->callable
        self.trails = {}
        self.trail_order = []

        # input bindings
        self.bindings = {}      # action -> [keynames]
        self._keys_down = set() # keyname strings down
        self._actions_down = set()
        self._actions_edge = set()

        # pointer state (touch/mouse)
        self.pointer_down = False
        self.pointer_pos = (0,0)

        # internal asset cache
        self._img = {}

    # ---- entity access ----
    def E(self, name):
        return self.entities.get(name)

    def all_tag(self, tag):
        out = []
        names = self.tags.get(tag, set())
        for n in names:
            e = self.entities.get(n)
            if e and e.alive:
                out.append(e)
        return out

    def _add_entity(self, e):
        self.entities[e.name] = e
        if e.tag:
            if e.tag not in self.tags:
                self.tags[e.tag] = set()
            self.tags[e.tag].add(e.name)

    def _remove_entity(self, name):
        e = self.entities.get(name)
        if not e: return
        e.alive = False
        if e.tag and e.tag in self.tags and name in self.tags[e.tag]:
            self.tags[e.tag].remove(name)
        if name in self.entities:
            del self.entities[name]

    # ---- input API (for game code) ----
    def down(self, action):
        return action in self._actions_down

    def pressed(self, action):
        return action in self._actions_edge

    # ---- coords/collisions ----
    def _to_px_center(self, e):
        # Defensive: x/y müssen Zahlen sein
        ex = _safe_float(getattr(e, "x", 0.0), 0.0)
        ey = _safe_float(getattr(e, "y", 0.0), 0.0)

        if e.space == "tile":
            t = _safe_float(self.tile, 32.0)
            return (ex * t + t/2.0, ey * t + t/2.0)

        return (ex, ey)

    def _aabb_px(self, e):
        cx, cy = self._to_px_center(e)

        ew = _safe_float(getattr(e, "w", 0.0), 0.0)
        eh = _safe_float(getattr(e, "h", 0.0), 0.0)

        ## Wenn das hier auffällig ist, loggen wir EINMAL pro Call
        #if ew <= 0 or eh <= 0:
        #    _dbg("AABB warn: entity=%s tag=%s w=%s h=%s x=%s y=%s space=%s" % (
        #        getattr(e, "name", "?"),
        #        getattr(e, "tag", ""),
        #        str(getattr(e, "w", None)),
        #        str(getattr(e, "h", None)),
        #        str(getattr(e, "x", None)),
        #        str(getattr(e, "y", None)),
        #        str(getattr(e, "space", None))
        #    ))

        try:
            return pygame.Rect(int(cx - ew/2.0), int(cy - eh/2.0), int(ew), int(eh))
        except Exception as ex:
            _dbg("AABB ERROR: %s entity=%s x=%s y=%s w=%s h=%s cx=%s cy=%s space=%s" % (
                str(ex),
                getattr(e, "name", "?"),
                str(getattr(e, "x", None)),
                str(getattr(e, "y", None)),
                str(getattr(e, "w", None)),
                str(getattr(e, "h", None)),
                str(cx), str(cy),
                str(getattr(e, "space", None))
            ))
            # super safe fallback rect
            return pygame.Rect(0, 0, 1, 1)

    def _collide(self, a, b):
        return self._aabb_px(a).colliderect(self._aabb_px(b))

    def in_zone(self, ent_name, zone_name):
        e = self.E(ent_name)
        z = self.zones.get(zone_name)
        if not e or not z: return False
        px, py = self._to_px_center(e)
        return z.rect.collidepoint(int(px), int(py))

    # ---- helpers exposed to game code ----
    def grid_step(self, ent_name, dx, dy):
        e = self.E(ent_name)
        if not e or not e.alive or not _fc_entity_enabled(e): return
        if e.grid_t > 0.0: return
        e.x += dx
        e.y += dy
        e.grid_t = e.grid_cd

    def bounce(self, a, b):
        ax, ay = self._to_px_center(a)
        bx, by = self._to_px_center(b)
        dx = ax - bx
        dy = ay - by
        if abs(dx) > abs(dy):
            a.vx = -a.vx
        else:
            a.vy = -a.vy

    def bounce_walls(self, e, top=True, left=True, right=True, bottom=False):
        # px space only, common for Pong/Breakout
        if e.space != "px":
            return
        halfw = e.w/2.0
        halfh = e.h/2.0
        if left and e.x < halfw:
            e.x = halfw
            e.vx = abs(e.vx)
        if right and e.x > self.window[0] - halfw:
            e.x = self.window[0] - halfw
            e.vx = -abs(e.vx)
        if top and e.y < halfh:
            e.y = halfh
            e.vy = abs(e.vy)
        if bottom and e.y > self.window[1] - halfh:
            e.y = self.window[1] - halfh
            e.vy = -abs(e.vy)

    # ---- assets / draw ----
    def _resolve_asset(self, spec):
        if self.asset_resolver is not None:
            try:
                return self.asset_resolver(spec)
            except Exception:
                return spec
        return spec

    def _load_image(self, spec):
        if spec is None:
            return None

        if _is_list(spec):
            try:
                cache_key = str(spec)
            except Exception:
                cache_key = spec[0]

            if cache_key in self._img:
                return self._img[cache_key]

            try:
                image_spec = spec[0]
                rect_spec = spec[1] if len(spec) > 1 else None
                size_spec = spec[2] if len(spec) > 2 else None
                flip_spec = spec[3] if len(spec) > 3 else None

                img = pygame.image.load(self._resolve_asset(image_spec))

                if rect_spec is not None:
                    img = img.subsurface(rect_spec)

                if size_spec is not None:
                    try:
                        if hasattr(pygame, "transform") and hasattr(pygame.transform, "scale"):
                            img = pygame.transform.scale(img, (int(size_spec[0]), int(size_spec[1])))
                    except Exception:
                        pass

                if flip_spec is not None:
                    try:
                        flip_x = bool(flip_spec[0])
                        flip_y = bool(flip_spec[1])
                        if (flip_x or flip_y) and hasattr(pygame, "transform") and hasattr(pygame.transform, "flip"):
                            flipped = pygame.transform.flip(img, flip_x, flip_y)
                            if flipped is not None:
                                img = flipped
                    except Exception:
                        pass

            except Exception:
                img = None

            # Wichtig: fehlgeschlagene URL-/Atlas-Ladevorgänge nicht dauerhaft cachen.
            if img is not None:
                self._img[cache_key] = img

            return img

        if spec in self._img:
            return self._img[spec]

        try:
            img = pygame.image.load(self._resolve_asset(spec))
        except Exception:
            img = None

        # Wichtig: None nicht cachen, damit ein späterer Versuch möglich bleibt.
        if img is not None:
            self._img[spec] = img

        return img

    def _draw_text(self, screen, text, x, y, size=18, color=(235,235,235)):
        try:
            font = pygame.font.Font(None, int(size))
            surf = font.render(str(text), 1, color)
            screen.blit(surf, (int(x), int(y)))
        except Exception:
            pass

    def _world_to_screen(self, x, y):
        if not self.camera_enabled:
            return (x, y)
        sx = (x - self.camera_x) * self.camera_zoom + self.window[0] / 2.0
        sy = (y - self.camera_y) * self.camera_zoom + self.window[1] / 2.0
        sx += self.camera_shake_x
        sy += self.camera_shake_y
        return (sx, sy)

    def _screen_to_world(self, x, y):
        if not self.camera_enabled:
            return (x, y)
        x -= self.camera_shake_x
        y -= self.camera_shake_y
        return ((x - self.window[0] / 2.0) / self.camera_zoom + self.camera_x,
                (y - self.window[1] / 2.0) / self.camera_zoom + self.camera_y)


# ------------------------
# Module-level singleton state
# ------------------------

_CTX = FrameCraftContext()
_SCENES = {}          # scene_name -> build_fn
_ACTIVE_SCENE = None  # name currently built
_FC_UPDATE_HOOKS = []
_FC_SHUTDOWN_CALLBACKS = []
_FC_SHUTDOWN_DONE = False
_FC_SHUTTING_DOWN = False

# Native audio state is deliberately private and bounded.
_FC_NATIVE_AUDIO_FAILED = False
_FC_NATIVE_AUDIO_FORMAT = None
_FC_NATIVE_AUDIO_CACHE = {}
_FC_NATIVE_AUDIO_CACHE_ORDER = []
_FC_NATIVE_AUDIO_CACHE_BYTES = 0
_FC_NATIVE_AUDIO_VOICES = {}
_FC_NATIVE_AUDIO_NEXT_HANDLE = 1


def _fc_reset_runtime(ctx):
    # Keep config; reset runtime containers
    STOP_ALL_SOUNDS()
    if gfx is not None and hasattr(gfx, "reset_effects"):
        gfx.reset_effects()
    _fc_camera_reset(ctx)
    ctx.transition = None
    ctx.flash = None
    ctx.background_spec = None
    ctx.background_layers = None
    ctx.background_size = None
    ctx.time = 0.0
    ctx.dt = 0.016
    ctx.running = True
    ctx.paused = False
    ctx.pause_rules = []
    ctx.rules = []

    ctx.entities = {}
    ctx.animations.clear()
    ctx.frame_animations.clear()
    ctx.tags = {}
    ctx.zones = {}
    ctx.collisions = []
    ctx.timers = []
    ctx.tile_handlers = []
    ctx.tile_contacts = {}
    ctx.scheduled.clear()
    ctx.boards = {}
    ctx._tilemap_order = []
    ctx.vbuttons = []
    ctx.fn = {}
    ctx.trails = {}
    ctx.trail_order = []

    ctx.bindings = {}
    ctx._keys_down = set()
    ctx._actions_down = set()
    ctx._actions_edge = set()

    ctx.pointer_down = False
    ctx.pointer_pos = (0,0)

    if ui is not None:
        try: ui.UI_RESET()
        except Exception: pass


def _fc_build(scene_name, preserve_transition=False):
    global _ACTIVE_SCENE
    build = _SCENES.get(scene_name)
    if not build:
        raise ValueError("frameCraft: scene not found: %s" % scene_name)
    transition = _CTX.transition if preserve_transition else None
    _CTX.scene_generation += 1
    _fc_reset_runtime(_CTX)
    _CTX.scene = scene_name
    _ACTIVE_SCENE = scene_name
    # copy default vars from last SCENE(...) call into ctx.vars
    # NOTE: SCENE sets _CTX.vars template; we clone it here
    _CTX.vars = dict(_CTX.vars)
    build(_CTX)
    if preserve_transition and transition is not None and _CTX.running:
        _CTX.transition = transition


# ============================================================
#  Hooks for CodeRoom pygame engine loop
# ============================================================

def FC_BOOT(scene_name=None):
    """Call once before first frame (or after reset) to build the scene."""
    if pygame is None:
        raise Exception("frameCraft: pygame not available")
    if scene_name is None:
        scene_name = _CTX.scene
    _CTX.globals.clear()
    _fc_build(scene_name)


def _fc_run_update_hooks(events, dt):
    generation = _CTX.scene_generation
    paused = _CTX.paused
    for fn in list(_FC_UPDATE_HOOKS):
        fn(events or (), dt)
        if (_CTX.scene_generation != generation or _CTX.paused != paused or
                not _CTX.running or _CTX.transition is not None):
            return False
    return True


def _fc_update_transition(ctx, dt):
    transition = ctx.transition
    if transition is None:
        return
    transition["elapsed"] += max(0.0, float(dt))
    if not transition["switched"] and transition["elapsed"] >= transition["duration"] * 0.5:
        transition["switched"] = True
        generation = ctx.scene_generation
        _fc_build(transition["target"], preserve_transition=True)
        if not ctx.running or (ctx.scene_generation != generation + 1 and
                               ctx.transition is not transition):
            return
    if transition["elapsed"] >= transition["duration"] and ctx.transition is transition:
        ctx.transition = None


def TRANSITION(name, effect="curtain", duration=0.8, color=(0,0,0)):
    effects = ("wipe_left", "wipe_right", "wipe_up", "wipe_down", "curtain",
               "shutter", "blinds", "mosaic", "iris")
    if effect not in effects:
        raise ValueError("unknown transition effect: %s" % effect)
    if name not in _SCENES or not _SCENES.get(name):
        raise ValueError("frameCraft: scene not found: %s" % name)
    try:
        duration = float(duration)
    except Exception:
        raise ValueError("duration must be finite and nonnegative")
    if duration < 0.0 or math.isnan(duration) or math.isinf(duration):
        raise ValueError("duration must be finite and nonnegative")
    if _CTX.transition is not None:
        return False
    validated_color = gfx.Trail(1, color=color).color if gfx is not None else color
    if duration == 0.0:
        GOTO(name)
        return True
    _CTX.transition = {"target": name, "effect": effect,
                       "duration": duration, "elapsed": 0.0,
                       "color": validated_color, "switched": False}
    return True


def IS_TRANSITIONING():
    return _CTX.transition is not None


def FLASH(color=(255,255,255), duration=0.08):
    try:
        duration = float(duration)
    except Exception:
        raise ValueError("duration must be finite and nonnegative")
    if duration < 0.0 or math.isnan(duration) or math.isinf(duration):
        raise ValueError("duration must be finite and nonnegative")
    if duration == 0.0:
        _CTX.flash = None
        return
    validated_color = gfx.Trail(1, color=color).color if gfx is not None else color
    _CTX.flash = {"color": validated_color, "remaining": duration}

def FC_STEP(events, dt):
    """
    Called each frame by CodeRoom's existing engine.
    - events: list of pygame events (already collected by host) OR None
    - dt: delta time seconds
    """
    if not _CTX.running:
        return
    generation = _CTX.scene_generation
    if _CTX.transition is not None:
        _fc_update_input(events)
        if _CTX.running and _CTX.transition is not None:
            _fc_update_transition(_CTX, dt)
        return
    if _CTX.paused:
        _fc_update_input(events)
        if _CTX.scene_generation != generation or not _CTX.running:
            return
        _CTX.dt = 0.0
        if not _fc_run_update_hooks(events, dt):
            return
        if not _CTX.paused:
            return
        for fn in list(_CTX.pause_rules):
            fn(_CTX)
            if (_CTX.scene_generation != generation or
                    not _CTX.paused or not _CTX.running or
                    _CTX.transition is not None):
                return
        return
    _fc_update_input(events)
    if (_CTX.scene_generation != generation or _CTX.paused or
            not _CTX.running or _CTX.transition is not None):
        return
    _CTX.dt = float(dt)
    _CTX.time += _CTX.dt
    if not _fc_run_update_hooks(events, _CTX.dt):
        return
    if _CTX.flash is not None:
        _CTX.flash["remaining"] -= max(0.0, _CTX.dt)
        if _CTX.flash["remaining"] <= 0.0:
            _CTX.flash = None
    if gfx is not None and hasattr(gfx, "update_effects"):
        gfx.update_effects(_CTX.dt, _CTX.time)
    if _CTX.scene_generation != generation or _CTX.transition is not None:
        return
    if _CTX.paused or not _CTX.running:
        return
    _fc_tick_timers()
    if _CTX.scene_generation != generation or _CTX.paused or not _CTX.running or _CTX.transition is not None: return
    _fc_tick_entities()
    if _CTX.scene_generation != generation or _CTX.paused or not _CTX.running or _CTX.transition is not None: return
    _fc_update_animations(_CTX)
    if _CTX.scene_generation != generation or _CTX.paused or not _CTX.running or _CTX.transition is not None: return
    _fc_update_frame_animations(_CTX)
    if _CTX.scene_generation != generation or _CTX.paused or not _CTX.running or _CTX.transition is not None: return
    _fc_update_scheduled(_CTX)
    if _CTX.scene_generation != generation or _CTX.paused or not _CTX.running or _CTX.transition is not None: return
    _fc_update_sound_sequences(_CTX)
    if _CTX.scene_generation != generation or _CTX.paused or not _CTX.running or _CTX.transition is not None: return
    _fc_run_rules()
    if _CTX.scene_generation != generation or _CTX.paused or not _CTX.running or _CTX.transition is not None: return
    _fc_run_collisions()
    if _CTX.scene_generation != generation or _CTX.paused or not _CTX.running or _CTX.transition is not None: return
    _fc_update_tile_contacts(_CTX)
    if _CTX.scene_generation != generation or _CTX.paused or not _CTX.running or _CTX.transition is not None: return
    _fc_camera_effects_update(_CTX)
    if _CTX.scene_generation != generation or _CTX.paused or not _CTX.running or _CTX.transition is not None: return
    _fc_camera_follow_update(_CTX)

def FC_DRAW(screen):
    """Called each frame by host to draw onto the existing screen/canvas."""
    # sync actual window size from host screen
    try:
        old_window = _CTX.window
        _CTX.window = screen.get_size()
        if _CTX.window != old_window:
            _fc_camera_clamp(_CTX)
    except Exception:
        pass
    _fc_render(screen)
    if _CTX.flash is not None and gfx is not None:
        gfx._draw_flash(screen, _CTX.flash["color"])
    if _CTX.transition is not None and gfx is not None:
        transition = _CTX.transition
        t = transition["elapsed"] / transition["duration"]
        p = t * 2.0 if t <= 0.5 else (1.0 - t) * 2.0
        p = max(0.0, min(1.0, p))
        gfx._draw_transition(screen, transition["effect"],
                             p * p * (3.0 - 2.0 * p), transition["color"])

def FC_RESET(scene_name=None):
    """Rebuild current scene (or a new one)."""
    if scene_name is None:
        scene_name = _CTX.scene
    _fc_build(scene_name)


def GOTO(name):
    if name not in _SCENES or not _SCENES.get(name):
        raise ValueError("frameCraft: scene not found: %s" % name)
    _fc_build(name)
    return True


def CURRENT_SCENE():
    return _CTX.scene


def PAUSE():
    _CTX.paused = True
    return _CTX.paused


def RESUME():
    _CTX.paused = False
    return _CTX.paused


def TOGGLE_PAUSE():
    _CTX.paused = not _CTX.paused
    return _CTX.paused


def IS_PAUSED():
    return _CTX.paused


def SET_GLOBAL(name, value):
    if not isinstance(name, basestring) or not name.strip():
        raise ValueError("global name must be a non-empty string")
    _CTX.globals[name] = value
    return value


def GET_GLOBAL(name, default=None):
    return _CTX.globals.get(name, default)


def CLEAR_GLOBALS():
    _CTX.globals.clear()


def FC_STOP():
    STOP_ALL_SOUNDS()
    _CTX.running = False


def ON_UPDATE(callback):
    """Register callback(events, dt) after input and before scene update iteration."""
    if not callable(callback):
        raise TypeError("callback must be callable")
    if callback not in _FC_UPDATE_HOOKS:
        _FC_UPDATE_HOOKS.append(callback)
    return callback


def OFF_UPDATE(callback):
    if callback in _FC_UPDATE_HOOKS:
        _FC_UPDATE_HOOKS.remove(callback)


def ON_SHUTDOWN(callback):
    """Register a callback for standalone runtime cleanup."""
    if not callable(callback):
        raise TypeError("callback must be callable")
    if _FC_SHUTTING_DOWN:
        raise RuntimeError("cannot register a shutdown callback during shutdown")
    global _FC_SHUTDOWN_DONE
    if _FC_SHUTDOWN_DONE:
        _FC_SHUTDOWN_DONE = False
    if callback not in _FC_SHUTDOWN_CALLBACKS:
        _FC_SHUTDOWN_CALLBACKS.append(callback)
    return callback


def OFF_SHUTDOWN(callback):
    if callback in _FC_SHUTDOWN_CALLBACKS:
        _FC_SHUTDOWN_CALLBACKS.remove(callback)


def FC_SHUTDOWN():
    """Run cleanup callbacks once, continuing if an individual callback fails."""
    global _FC_SHUTDOWN_DONE, _FC_SHUTTING_DOWN
    if _FC_SHUTDOWN_DONE:
        return
    _FC_SHUTDOWN_DONE = True
    _FC_SHUTTING_DOWN = True
    callbacks = list(_FC_SHUTDOWN_CALLBACKS)
    _FC_SHUTDOWN_CALLBACKS[:] = []
    for callback in callbacks:
        try:
            callback()
        except Exception as exc:
            _dbg("shutdown callback failed: %s" % exc)
    try:
        FC_STOP()
    except Exception as exc:
        _dbg("runtime stop failed: %s" % exc)
    _FC_UPDATE_HOOKS[:] = []
    _FC_SHUTTING_DOWN = False


def _fc_audio_backend():
    try:
        mixer = pygame.mixer
        if hasattr(mixer, "_cr_play"):
            return "coderoom"
    except Exception:
        mixer = None
    if mixer is not None:
        try:
            if (hasattr(mixer, "get_init") and hasattr(mixer, "init") and
                    hasattr(mixer, "Sound") and hasattr(mixer, "Channel") and
                    hasattr(mixer, "find_channel")):
                return "native"
        except Exception:
            pass
    return None


def AUDIO_AVAILABLE():
    return _fc_audio_backend() is not None


def _fc_audio_number(value, name):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("%s must be a finite number" % name)
    value = float(value)
    if math.isnan(value) or math.isinf(value):
        raise ValueError("%s must be a finite number" % name)
    return value


def _fc_audio_play(spec):
    backend = _fc_audio_backend()
    if backend == "native":
        return _fc_native_play(spec)
    if backend != "coderoom":
        return None
    if _CTX.audio_muted or _CTX.audio_volume == 0.0:
        return None
    try:
        handle = pygame.mixer._cr_play(spec)
        if isinstance(handle, (int, float)) and not isinstance(handle, bool):
            return handle
    except Exception:
        return None
    return None


def _fc_native_audio_init():
    global _FC_NATIVE_AUDIO_FAILED, _FC_NATIVE_AUDIO_FORMAT
    if _FC_NATIVE_AUDIO_FAILED or pygame is None:
        return False
    try:
        mixer = pygame.mixer
        current = mixer.get_init()
        if not current:
            mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
            current = mixer.get_init()
        if not current or len(current) < 3:
            raise RuntimeError("mixer format unavailable")
        frequency, sample_size, channels = int(current[0]), int(current[1]), int(current[2])
        if frequency <= 0 or sample_size != -16 or channels not in (1, 2):
            raise RuntimeError("unsupported mixer format")
        fmt = (frequency, channels, sample_size)
        if _FC_NATIVE_AUDIO_FORMAT is not None and _FC_NATIVE_AUDIO_FORMAT != fmt:
            _fc_native_audio_cleanup()
        _FC_NATIVE_AUDIO_FORMAT = fmt
        return True
    except Exception:
        _FC_NATIVE_AUDIO_FAILED = True
        return False


def _fc_native_create_sound(spec):
    global _FC_NATIVE_AUDIO_CACHE_BYTES
    if not _fc_native_audio_init():
        return None
    try:
        from array import array
        rate, channels, sample_size = _FC_NATIVE_AUDIO_FORMAT
        key = (spec["type"], spec["frequency"], spec["endFrequency"],
               spec["duration"], spec["attack"], spec["release"], spec["delay"],
               rate, channels, sample_size)
        cached = _FC_NATIVE_AUDIO_CACHE.get(key)
        if cached is not None:
            return cached[0]
        count = int(round(spec["duration"] * rate))
        silence = int(round(spec["delay"] * rate))
        samples = array("h", [0]) * (silence * channels)
        phase = 0.0
        state = 12345
        start = spec["frequency"]
        end = spec["endFrequency"]
        nyquist = rate * 0.5
        if start > nyquist * 0.999:
            start = nyquist * 0.999
        if end > nyquist * 0.999:
            end = nyquist * 0.999
        for i in range(count):
            t = float(i) / rate
            progress = float(i) / max(1, count - 1)
            if start > 0.0 and end > 0.0:
                freq = start * math.exp(math.log(end / start) * progress)
            else:
                freq = start + (end - start) * progress
            freq = max(0.0, min(nyquist * 0.999, freq))
            if spec["type"] == "noise":
                state = (state * 25173 + 13849) % 65536
                sample = (state / 32767.5) - 1.0
            else:
                cycle = (phase / (2.0 * math.pi)) % 1.0
                if spec["type"] == "sine": sample = math.sin(phase)
                elif spec["type"] == "square": sample = 1.0 if cycle < 0.5 else -1.0
                elif spec["type"] == "triangle": sample = 1.0 - 4.0 * abs(cycle - 0.5)
                else: sample = 2.0 * cycle - 1.0
                phase += 2.0 * math.pi * freq / rate
            envelope = 1.0
            if spec["attack"] > 0.0 and t < spec["attack"]:
                envelope = min(envelope, t / spec["attack"])
            remaining = spec["duration"] - t
            if spec["release"] > 0.0 and remaining < spec["release"]:
                envelope = min(envelope, max(0.0, remaining / spec["release"]))
            value = int(max(-32768, min(32767, sample * envelope * 32767.0)))
            for unused in range(channels):
                samples.append(value)
        try:
            pcm = samples.tobytes()
        except AttributeError:
            pcm = samples.tostring()
        sound = pygame.mixer.Sound(buffer=pcm)
        size = len(pcm)
        if size <= 8 * 1024 * 1024:
            while (_FC_NATIVE_AUDIO_CACHE_ORDER and
                   (len(_FC_NATIVE_AUDIO_CACHE_ORDER) >= 32 or
                    _FC_NATIVE_AUDIO_CACHE_BYTES + size > 8 * 1024 * 1024)):
                old_key = _FC_NATIVE_AUDIO_CACHE_ORDER.pop(0)
                old_sound, old_size = _FC_NATIVE_AUDIO_CACHE.pop(old_key)
                _FC_NATIVE_AUDIO_CACHE_BYTES -= old_size
            _FC_NATIVE_AUDIO_CACHE[key] = (sound, size)
            _FC_NATIVE_AUDIO_CACHE_ORDER.append(key)
            _FC_NATIVE_AUDIO_CACHE_BYTES += size
        return sound
    except Exception:
        return None


def _fc_native_audio_update_volume():
    for handle in list(_FC_NATIVE_AUDIO_VOICES.keys()):
        voice = _FC_NATIVE_AUDIO_VOICES.get(handle)
        if voice is None:
            continue
        try:
            channel = voice["channel"]
            if not channel.get_busy() or (hasattr(channel, "get_sound") and
                    channel.get_sound() is not voice["sound"]):
                del _FC_NATIVE_AUDIO_VOICES[handle]
                continue
            channel.set_volume(0.0 if _CTX.audio_muted else
                               voice["volume"] * _CTX.audio_volume)
        except Exception:
            _FC_NATIVE_AUDIO_VOICES.pop(handle, None)


def _fc_native_play(spec):
    global _FC_NATIVE_AUDIO_NEXT_HANDLE
    if _CTX.audio_muted or _CTX.audio_volume == 0.0:
        return None
    sound = _fc_native_create_sound(spec)
    if sound is None:
        return None
    _fc_native_audio_update_volume()
    if len(_FC_NATIVE_AUDIO_VOICES) >= 24:
        return None
    channel = None
    handle = None
    try:
        channel = pygame.mixer.find_channel(False)
        if channel is None or channel.get_busy():
            return None
        channel.play(sound)
        channel.set_volume(spec["volume"] * _CTX.audio_volume)
        handle = _FC_NATIVE_AUDIO_NEXT_HANDLE
        _FC_NATIVE_AUDIO_NEXT_HANDLE += 1
        _FC_NATIVE_AUDIO_VOICES[handle] = {"handle": handle, "channel": channel,
                                           "sound": sound, "volume": spec["volume"]}
        return handle
    except Exception:
        if handle is not None:
            _FC_NATIVE_AUDIO_VOICES.pop(handle, None)
        if channel is not None:
            try:
                if hasattr(channel, "get_sound") and channel.get_sound() is sound:
                    channel.stop()
            except Exception:
                pass
        return None


def _fc_native_stop(handle):
    voice = _FC_NATIVE_AUDIO_VOICES.get(handle)
    if voice is None:
        return False
    try:
        channel = voice["channel"]
        if (hasattr(channel, "get_sound") and channel.get_sound() is not voice["sound"]):
            del _FC_NATIVE_AUDIO_VOICES[handle]
            return False
        channel.stop()
        del _FC_NATIVE_AUDIO_VOICES[handle]
        return True
    except Exception:
        _FC_NATIVE_AUDIO_VOICES.pop(handle, None)
        return False


def _fc_native_stop_all():
    for handle in list(_FC_NATIVE_AUDIO_VOICES.keys()):
        _fc_native_stop(handle)


def _fc_native_is_playing(handle):
    voice = _FC_NATIVE_AUDIO_VOICES.get(handle)
    if voice is None:
        return False
    try:
        channel = voice["channel"]
        playing = channel.get_busy()
        if hasattr(channel, "get_sound") and channel.get_sound() is not voice["sound"]:
            playing = False
        if not playing:
            del _FC_NATIVE_AUDIO_VOICES[handle]
        return bool(playing)
    except Exception:
        _FC_NATIVE_AUDIO_VOICES.pop(handle, None)
        return False


def _fc_native_audio_cleanup():
    global _FC_NATIVE_AUDIO_CACHE_BYTES, _FC_NATIVE_AUDIO_FORMAT
    _fc_native_stop_all()
    _FC_NATIVE_AUDIO_CACHE.clear()
    _FC_NATIVE_AUDIO_CACHE_ORDER[:] = []
    _FC_NATIVE_AUDIO_CACHE_BYTES = 0
    _FC_NATIVE_AUDIO_FORMAT = None


_FC_SOUND_PRESETS = {
    "jump": {"wave": "triangle", "frequency": 280, "end_frequency": 880, "duration": 0.180, "volume": 0.65, "attack": 0.005, "release": 0.070},
    "double_jump": {"wave": "sine", "frequency": 520, "end_frequency": 1320, "duration": 0.160, "volume": 0.60, "attack": 0.005, "release": 0.060},
    "land": {"wave": "noise", "frequency": 180, "end_frequency": 65, "duration": 0.100, "volume": 0.40, "attack": 0.002, "release": 0.090},
    "step": {"wave": "noise", "frequency": 350, "end_frequency": 120, "duration": 0.065, "volume": 0.22, "attack": 0.002, "release": 0.055},
    "dash": {"wave": "noise", "frequency": 1800, "end_frequency": 250, "duration": 0.140, "volume": 0.45, "attack": 0.005, "release": 0.110},
    "bounce": {"wave": "sine", "frequency": 180, "end_frequency": 650, "duration": 0.160, "volume": 0.65, "attack": 0.003, "release": 0.100},
    "fall": {"wave": "triangle", "frequency": 750, "end_frequency": 90, "duration": 0.450, "volume": 0.50, "attack": 0.010, "release": 0.180},
    "teleport": {"wave": "sine", "frequency": 180, "end_frequency": 2400, "duration": 0.320, "volume": 0.55, "attack": 0.020, "release": 0.100},
    "coin": {"wave": "sine", "frequency": 950, "end_frequency": 1650, "duration": 0.140, "volume": 0.65, "attack": 0.002, "release": 0.090},
    "gem": {"wave": "sine", "frequency": 1350, "end_frequency": 2600, "duration": 0.220, "volume": 0.55, "attack": 0.003, "release": 0.160},
    "pickup": {"wave": "triangle", "frequency": 440, "end_frequency": 920, "duration": 0.120, "volume": 0.60, "attack": 0.003, "release": 0.065},
    "powerup": {"wave": "triangle", "frequency": 220, "end_frequency": 1760, "duration": 0.400, "volume": 0.65, "attack": 0.010, "release": 0.110},
    "powerdown": {"wave": "triangle", "frequency": 1100, "end_frequency": 130, "duration": 0.380, "volume": 0.55, "attack": 0.005, "release": 0.160},
    "heal": {"wave": "sine", "frequency": 420, "end_frequency": 1250, "duration": 0.300, "volume": 0.50, "attack": 0.030, "release": 0.180},
    "unlock": {"wave": "triangle", "frequency": 650, "end_frequency": 1450, "duration": 0.180, "volume": 0.60, "attack": 0.003, "release": 0.100},
    "checkpoint": {"wave": "sine", "frequency": 600, "end_frequency": 1200, "duration": 0.260, "volume": 0.65, "attack": 0.010, "release": 0.150},
    "laser": {"wave": "sawtooth", "frequency": 1500, "end_frequency": 180, "duration": 0.160, "volume": 0.35, "attack": 0.002, "release": 0.110},
    "shoot": {"wave": "square", "frequency": 450, "end_frequency": 70, "duration": 0.100, "volume": 0.32, "attack": 0.002, "release": 0.080},
    "missile": {"wave": "noise", "frequency": 1200, "end_frequency": 100, "duration": 0.450, "volume": 0.55, "attack": 0.015, "release": 0.200},
    "explosion": {"wave": "noise", "frequency": 240, "end_frequency": 35, "duration": 0.650, "volume": 0.85, "attack": 0.002, "release": 0.580},
    "hit": {"wave": "noise", "frequency": 650, "end_frequency": 90, "duration": 0.120, "volume": 0.65, "attack": 0.002, "release": 0.100},
    "hurt": {"wave": "sawtooth", "frequency": 320, "end_frequency": 75, "duration": 0.220, "volume": 0.40, "attack": 0.003, "release": 0.160},
    "shield": {"wave": "sine", "frequency": 280, "end_frequency": 1100, "duration": 0.280, "volume": 0.55, "attack": 0.015, "release": 0.150},
    "zap": {"wave": "square", "frequency": 1800, "end_frequency": 120, "duration": 0.090, "volume": 0.25, "attack": 0.002, "release": 0.070},
    "door_open": {"wave": "triangle", "frequency": 100, "end_frequency": 320, "duration": 0.350, "volume": 0.45, "attack": 0.020, "release": 0.120},
    "door_close": {"wave": "triangle", "frequency": 320, "end_frequency": 75, "duration": 0.280, "volume": 0.50, "attack": 0.005, "release": 0.100},
    "switch": {"wave": "square", "frequency": 850, "end_frequency": 450, "duration": 0.055, "volume": 0.25, "attack": 0.002, "release": 0.040},
    "engine": {"wave": "sawtooth", "frequency": 65, "end_frequency": 140, "duration": 0.500, "volume": 0.25, "attack": 0.080, "release": 0.150},
    "thrust": {"wave": "noise", "frequency": 350, "end_frequency": 850, "duration": 0.350, "volume": 0.40, "attack": 0.050, "release": 0.150},
    "splash": {"wave": "noise", "frequency": 1800, "end_frequency": 350, "duration": 0.300, "volume": 0.45, "attack": 0.005, "release": 0.240},
    "break": {"wave": "noise", "frequency": 2400, "end_frequency": 180, "duration": 0.200, "volume": 0.65, "attack": 0.002, "release": 0.170},
    "collision": {"wave": "noise", "frequency": 450, "end_frequency": 60, "duration": 0.180, "volume": 0.65, "attack": 0.002, "release": 0.155},
    "click": {"wave": "sine", "frequency": 850, "end_frequency": 550, "duration": 0.055, "volume": 0.45, "attack": 0.002, "release": 0.040},
    "hover": {"wave": "sine", "frequency": 1200, "end_frequency": 1350, "duration": 0.045, "volume": 0.20, "attack": 0.003, "release": 0.030},
    "confirm": {"wave": "triangle", "frequency": 550, "end_frequency": 1100, "duration": 0.150, "volume": 0.50, "attack": 0.005, "release": 0.080},
    "cancel": {"wave": "triangle", "frequency": 550, "end_frequency": 220, "duration": 0.150, "volume": 0.45, "attack": 0.005, "release": 0.080},
    "error": {"wave": "square", "frequency": 180, "end_frequency": 120, "duration": 0.220, "volume": 0.30, "attack": 0.005, "release": 0.130},
    "warning": {"wave": "triangle", "frequency": 720, "end_frequency": 520, "duration": 0.250, "volume": 0.50, "attack": 0.010, "release": 0.100},
    "tick": {"wave": "sine", "frequency": 1000, "end_frequency": 1000, "duration": 0.060, "volume": 0.45, "attack": 0.002, "release": 0.045},
    "alarm": {"wave": "sawtooth", "frequency": 450, "end_frequency": 1100, "duration": 0.400, "volume": 0.35, "attack": 0.015, "release": 0.080},
}


def SOUND_NAMES():
    return sorted(_FC_SOUND_PRESETS.keys())


def SOUND(name, volume=1.0, pitch=1.0, delay=0.0):
    if not isinstance(name, basestring):
        raise ValueError("sound name must be a string")
    name = name.strip().lower()
    if name not in _FC_SOUND_PRESETS:
        raise ValueError("unknown sound: %s" % name)
    volume = _fc_audio_number(volume, "volume")
    pitch = _fc_audio_number(pitch, "pitch")
    if volume < 0.0 or volume > 1.0:
        raise ValueError("volume must be between 0 and 1")
    if pitch < 0.1 or pitch > 4.0:
        raise ValueError("pitch must be between 0.1 and 4.0")
    preset = _FC_SOUND_PRESETS[name]
    frequency = max(20.0, min(18000.0, preset["frequency"] * pitch))
    end_frequency = max(20.0, min(18000.0, preset["end_frequency"] * pitch))
    return TONE(frequency=frequency, duration=preset["duration"],
                wave=preset["wave"], volume=preset["volume"] * volume,
                end_frequency=end_frequency, attack=preset["attack"],
                release=preset["release"], delay=delay)


def _fc_sequence_duration(events):
    duration = 0.0
    for event in events:
        preset = _FC_SOUND_PRESETS[event[1]]
        duration = max(duration, event[0] + preset["duration"])
    return duration


def _fc_sequence_stop_entry(sequence):
    for handle in list(sequence["handles"]):
        STOP_SOUND(handle)
    sequence["handles"] = []


def SOUND_SEQUENCE(name, events, repeat=False, volume=1.0):
    if not isinstance(name, basestring) or not name.strip():
        raise ValueError("sequence name must be a non-empty string")
    if not _is_list(events) or not events or len(events) > 256:
        raise ValueError("events must contain between 1 and 256 entries")
    volume = _fc_audio_number(volume, "volume")
    if volume < 0.0 or volume > 1.0:
        raise ValueError("volume must be between 0 and 1")
    copied = []
    previous = -1.0
    for event in events:
        if not isinstance(event, tuple) or len(event) not in (2, 3, 4):
            raise ValueError("each event must be a tuple of 2, 3 or 4 values")
        when = _fc_audio_number(event[0], "time")
        if when < 0.0 or when < previous:
            raise ValueError("event times must be nonnegative and ascending")
        sound_name = event[1]
        if not isinstance(sound_name, basestring):
            raise ValueError("sound name must be a string")
        sound_name = sound_name.strip().lower()
        if sound_name not in _FC_SOUND_PRESETS:
            raise ValueError("unknown sound: %s" % sound_name)
        event_volume = 1.0 if len(event) < 3 else _fc_audio_number(event[2], "volume")
        pitch = 1.0 if len(event) < 4 else _fc_audio_number(event[3], "pitch")
        if event_volume < 0.0 or event_volume > 1.0:
            raise ValueError("volume must be between 0 and 1")
        if pitch < 0.1 or pitch > 4.0:
            raise ValueError("pitch must be between 0.1 and 4")
        copied.append((when, sound_name, event_volume, pitch))
        previous = when
    sequence_duration = _fc_sequence_duration(copied)
    old = _CTX.sound_sequences.get(name)
    if old is not None:
        _fc_sequence_stop_entry(old)
    sequence = {"events": copied, "repeat": bool(repeat), "volume": volume,
                "duration": sequence_duration, "time": 0.0, "index": 0,
                "paused": False, "handles": []}
    _CTX.sound_sequences[name] = sequence
    _fc_sequence_fire_due(sequence)
    return name


def _fc_sequence_fire_due(sequence):
    events = sequence["events"]
    while sequence["index"] < len(events) and events[sequence["index"]][0] <= sequence["time"]:
        event = events[sequence["index"]]
        handle = SOUND(event[1], volume=sequence["volume"] * event[2], pitch=event[3])
        if handle is not None:
            sequence["handles"].append(handle)
        sequence["index"] += 1


def _fc_update_sound_sequences(ctx):
    if not ctx.sound_sequences:
        return
    dt = max(0.0, float(ctx.dt))
    for name in list(ctx.sound_sequences.keys()):
        sequence = ctx.sound_sequences.get(name)
        if sequence is None:
            continue
        sequence["handles"] = [handle for handle in sequence["handles"]
                               if SOUND_PLAYING(handle)]
        if sequence["paused"]:
            continue
        if sequence["repeat"] and sequence["time"] + dt >= sequence["duration"]:
            duration = sequence["duration"]
            total = sequence["time"] + dt
            cycles = int(total / duration) if duration > 0.0 else 1
            cycles = max(1, min(cycles, 1024))
            sequence["time"] = duration
            _fc_sequence_fire_due(sequence)
            sequence["time"] = total - cycles * duration
            sequence["index"] = 0
            _fc_sequence_fire_due(sequence)
        else:
            sequence["time"] += dt
            _fc_sequence_fire_due(sequence)
            if (not sequence["repeat"] and
                    sequence["time"] >= sequence["duration"]):
                del ctx.sound_sequences[name]


def SOUND_SEQUENCE_STOP(name):
    sequence = _CTX.sound_sequences.pop(name, None)
    if sequence is None:
        return False
    _fc_sequence_stop_entry(sequence)
    return True


def SOUND_SEQUENCE_PAUSE(name):
    sequence = _CTX.sound_sequences.get(name)
    if sequence is None:
        return False
    sequence["paused"] = True
    return True


def SOUND_SEQUENCE_RESUME(name):
    sequence = _CTX.sound_sequences.get(name)
    if sequence is None:
        return False
    sequence["paused"] = False
    return True


def SOUND_SEQUENCE_PLAYING(name):
    sequence = _CTX.sound_sequences.get(name)
    return bool(sequence is not None and not sequence["paused"])


def SOUND_SEQUENCE_STOP_ALL():
    for name in list(_CTX.sound_sequences.keys()):
        SOUND_SEQUENCE_STOP(name)


def TONE(frequency=440.0, duration=0.2, wave="sine", volume=0.5,
         end_frequency=None, attack=0.005, release=0.05, delay=0.0):
    frequency = _fc_audio_number(frequency, "frequency")
    duration = _fc_audio_number(duration, "duration")
    volume = _fc_audio_number(volume, "volume")
    attack = _fc_audio_number(attack, "attack")
    release = _fc_audio_number(release, "release")
    delay = _fc_audio_number(delay, "delay")
    if end_frequency is None:
        end_frequency = frequency
    else:
        end_frequency = _fc_audio_number(end_frequency, "end_frequency")
    if wave not in ("sine", "square", "triangle", "sawtooth", "noise"):
        raise ValueError("unsupported wave")
    if frequency < 20.0 or frequency > 18000.0:
        raise ValueError("frequency must be between 20 and 18000 Hz")
    if end_frequency < 20.0 or end_frequency > 18000.0:
        raise ValueError("end_frequency must be between 20 and 18000 Hz")
    if duration < 0.005 or duration > 10.0:
        raise ValueError("duration must be between 0.005 and 10 seconds")
    if volume < 0.0 or volume > 1.0:
        raise ValueError("volume must be between 0 and 1")
    if attack < 0.0 or release < 0.0:
        raise ValueError("attack and release must be nonnegative")
    if delay < 0.0 or delay > 10.0:
        raise ValueError("delay must be between 0 and 10 seconds")
    attack = min(attack, duration)
    release = min(release, duration)
    if attack + release > duration:
        scale = duration / (attack + release)
        attack *= scale
        release *= scale
    spec = {"type": wave, "frequency": float(frequency),
            "endFrequency": float(end_frequency), "duration": float(duration),
            "volume": float(volume), "attack": float(attack),
            "release": float(release), "delay": float(delay)}
    return _fc_audio_play(spec)


def STOP_SOUND(handle):
    backend = _fc_audio_backend()
    if backend == "native":
        return _fc_native_stop(handle)
    if handle is None or backend != "coderoom":
        return False
    try:
        return bool(pygame.mixer._cr_stop(handle))
    except Exception:
        return False


def STOP_ALL_SOUNDS():
    for sequence in list(_CTX.sound_sequences.values()):
        sequence["handles"] = []
    _CTX.sound_sequences.clear()
    backend = _fc_audio_backend()
    if backend == "native":
        _fc_native_stop_all()
    elif backend == "coderoom":
        try:
            pygame.mixer._cr_stop_all()
        except Exception:
            pass


def SOUND_PLAYING(handle):
    backend = _fc_audio_backend()
    if backend == "native":
        return _fc_native_is_playing(handle)
    if handle is None or backend != "coderoom":
        return False
    try:
        return bool(pygame.mixer._cr_is_playing(handle))
    except Exception:
        return False


_FC_AUDIO_UNSET = object()


def VOLUME(value=_FC_AUDIO_UNSET):
    if value is _FC_AUDIO_UNSET:
        return _CTX.audio_volume
    value = _fc_audio_number(value, "volume")
    value = max(0.0, min(1.0, value))
    _CTX.audio_volume = value
    if _fc_audio_backend() == "coderoom":
        try:
            pygame.mixer._cr_set_volume(value)
        except Exception:
            pass
    elif _fc_audio_backend() == "native":
        _fc_native_audio_update_volume()
    return _CTX.audio_volume


def MUTE():
    _CTX.audio_muted = True
    if _fc_audio_backend() == "coderoom":
        try:
            pygame.mixer._cr_mute(True)
        except Exception:
            pass
    elif _fc_audio_backend() == "native":
        _fc_native_audio_update_volume()


def UNMUTE():
    _CTX.audio_muted = False
    if _fc_audio_backend() == "coderoom":
        try:
            pygame.mixer._cr_mute(False)
        except Exception:
            pass
    elif _fc_audio_backend() == "native":
        _fc_native_audio_update_volume()


def IS_MUTED():
    return bool(_CTX.audio_muted)


def SEQUENCE(steps, repeat=False, duration=None):
    if not _is_list(steps) or not steps:
        raise ValueError("steps must be a non-empty list or tuple")

    copied_steps = []
    for step in steps:
        if not _is_list(step) or len(step) != 2:
            raise ValueError("each step must be a (time_seconds, handler) pair")
        step_time, handler = step
        if not isinstance(step_time, (int, float)) or step_time < 0:
            raise ValueError("step times must be nonnegative numbers")
        if not callable(handler):
            raise ValueError("step handlers must be callable")
        copied_steps.append((step_time, handler))

    copied_steps.sort(key=lambda item: item[0])
    last_time = copied_steps[-1][0]
    if duration is None:
        duration = last_time
    elif (not isinstance(duration, (int, float)) or duration < last_time or
          duration < 0):
        raise ValueError("duration must be at least the last step time")

    if repeat and duration <= 0:
        raise ValueError("repeating sequence duration must be positive")
    if not repeat and duration == 0:
        for step_time, handler in copied_steps:
            if step_time != 0:
                raise ValueError("zero-duration sequence only permits time-zero steps")

    handle = _CTX.schedule_next_id
    _CTX.schedule_next_id += 1
    _CTX.scheduled[handle] = {
        "steps": copied_steps,
        "elapsed": 0.0,
        "next_index": 0,
        "repeat": bool(repeat),
        "duration": duration
    }
    return handle


def AFTER(seconds, handler):
    if not isinstance(seconds, (int, float)) or seconds < 0:
        raise ValueError("seconds must be a nonnegative number")
    if not callable(handler):
        raise ValueError("handler must be callable")
    return SEQUENCE([(seconds, handler)], duration=seconds)


def CANCEL(handle):
    if handle in _CTX.scheduled:
        del _CTX.scheduled[handle]
        return True
    return False


def IS_SCHEDULED(handle):
    return handle in _CTX.scheduled


def _fc_update_scheduled(ctx):
    if not ctx.scheduled:
        return

    dt = max(0.0, ctx.dt)
    handles = sorted(ctx.scheduled.keys())
    scheduled = ctx.scheduled
    scene = ctx.scene
    generation = ctx.scene_generation
    for handle in handles:
        if ctx.scene_generation != generation or ctx.paused or not ctx.running:
            return
        entry = ctx.scheduled.get(handle)
        if entry is None:
            continue

        entry["elapsed"] += dt
        while entry["next_index"] < len(entry["steps"]):
            step_time, handler = entry["steps"][entry["next_index"]]
            if step_time > entry["elapsed"]:
                break
            entry["next_index"] += 1
            handler(ctx)
            if (ctx.scene_generation != generation or ctx.paused or
                    not ctx.running or ctx.scheduled is not scheduled or
                    ctx.scene != scene):
                return
            if ctx.scheduled.get(handle) is not entry:
                break

        if (ctx.scene_generation != generation or ctx.paused or
                not ctx.running or ctx.scheduled is not scheduled or
                ctx.scene != scene):
            return
        if ctx.scheduled.get(handle) is not entry:
            continue

        duration = entry["duration"]
        if entry["elapsed"] < duration:
            continue
        if not entry["repeat"]:
            if entry["next_index"] >= len(entry["steps"]):
                del ctx.scheduled[handle]
            continue

        entry["elapsed"] = entry["elapsed"] % duration
        entry["next_index"] = 0
        while entry["next_index"] < len(entry["steps"]):
            step_time, handler = entry["steps"][entry["next_index"]]
            if step_time > entry["elapsed"]:
                break
            entry["next_index"] += 1
            handler(ctx)
            if (ctx.scene_generation != generation or ctx.paused or
                    not ctx.running or ctx.scheduled is not scheduled or
                    ctx.scene != scene):
                return
            if ctx.scheduled.get(handle) is not entry:
                break


def _fc_camera_reset(ctx):
    ctx.camera_enabled = False
    ctx.camera_x = 0.0
    ctx.camera_y = 0.0
    ctx.camera_zoom = 1.0
    ctx.camera_bounds = None
    ctx.camera_follow_name = None
    ctx.camera_follow_smooth = 0.0
    ctx.camera_follow_deadzone = (0.0, 0.0)
    ctx.camera_follow_offset = (0.0, 0.0)
    ctx.camera_follow_axis = "both"
    ctx.camera_shake_strength = 0.0
    ctx.camera_shake_duration = 0.0
    ctx.camera_shake_elapsed = 0.0
    ctx.camera_shake_x = 0.0
    ctx.camera_shake_y = 0.0
    ctx.camera_zoom_start = 1.0
    ctx.camera_zoom_target = 1.0
    ctx.camera_zoom_duration = 0.0
    ctx.camera_zoom_elapsed = 0.0


def _fc_camera_effects_update(ctx):
    dt = max(0.0, ctx.dt)

    if ctx.camera_shake_duration > 0.0:
        ctx.camera_shake_elapsed += dt
        if ctx.camera_shake_elapsed >= ctx.camera_shake_duration:
            ctx.camera_shake_x = 0.0
            ctx.camera_shake_y = 0.0
            ctx.camera_shake_duration = 0.0
        else:
            t = ctx.camera_shake_elapsed / ctx.camera_shake_duration
            remaining = 1.0 - t
            amplitude = ctx.camera_shake_strength * remaining * remaining
            ctx.camera_shake_x = amplitude * (
                0.65 * math.sin(ctx.camera_shake_elapsed * 83.0)
                + 0.35 * math.sin(ctx.camera_shake_elapsed * 137.0))
            ctx.camera_shake_y = amplitude * (
                0.60 * math.sin(ctx.camera_shake_elapsed * 107.0)
                + 0.40 * math.sin(ctx.camera_shake_elapsed * 173.0))

    if ctx.camera_zoom_duration > 0.0:
        ctx.camera_zoom_elapsed += dt
        t = min(1.0, ctx.camera_zoom_elapsed / ctx.camera_zoom_duration)
        factor = t * t * (3.0 - 2.0 * t)
        ctx.camera_zoom = ctx.camera_zoom_start + (
            ctx.camera_zoom_target - ctx.camera_zoom_start) * factor
        _fc_camera_clamp(ctx)
        if t >= 1.0:
            ctx.camera_zoom = ctx.camera_zoom_target
            ctx.camera_zoom_duration = 0.0
            _fc_camera_clamp(ctx)


def _fc_camera_follow_update(ctx):
    if not ctx.camera_enabled or ctx.camera_follow_name is None:
        return
    e = ctx.entities.get(ctx.camera_follow_name)
    if e is None or not e.alive:
        return

    entity_x, entity_y = ctx._to_px_center(e)
    zoom = ctx.camera_zoom
    offset_x, offset_y = ctx.camera_follow_offset
    target_x = entity_x + offset_x / zoom
    target_y = entity_y + offset_y / zoom

    deadzone_width, deadzone_height = ctx.camera_follow_deadzone
    half_w = deadzone_width / (2.0 * zoom)
    half_h = deadzone_height / (2.0 * zoom)
    dx = target_x - ctx.camera_x
    dy = target_y - ctx.camera_y

    if dx > half_w:
        move_x = dx - half_w
    elif dx < -half_w:
        move_x = dx + half_w
    else:
        move_x = 0.0

    if dy > half_h:
        move_y = dy - half_h
    elif dy < -half_h:
        move_y = dy + half_h
    else:
        move_y = 0.0

    if ctx.camera_follow_axis == "x":
        move_y = 0.0
    elif ctx.camera_follow_axis == "y":
        move_x = 0.0

    if ctx.camera_follow_smooth == 0.0:
        factor = 1.0
    else:
        factor = 1.0 - math.exp(-ctx.camera_follow_smooth * max(0.0, ctx.dt))

    ctx.camera_x += move_x * factor
    ctx.camera_y += move_y * factor
    _fc_camera_clamp(ctx)


def _fc_camera_clamp(ctx):
    if ctx.camera_bounds is None:
        return
    x, y, width, height = ctx.camera_bounds
    half_w = ctx.window[0] / (2.0 * ctx.camera_zoom)
    half_h = ctx.window[1] / (2.0 * ctx.camera_zoom)
    if width <= 2.0 * half_w:
        ctx.camera_x = x + width / 2.0
    else:
        ctx.camera_x = max(x + half_w, min(ctx.camera_x, x + width - half_w))
    if height <= 2.0 * half_h:
        ctx.camera_y = y + height / 2.0
    else:
        ctx.camera_y = max(y + half_h, min(ctx.camera_y, y + height - half_h))


def _fc_camera_rect(ctx, rect):
    if not getattr(ctx, "camera_enabled", False):
        return rect
    zoom = _safe_float(getattr(ctx, "camera_zoom", 1.0), 1.0)
    try:
        x, y = ctx._world_to_screen(rect.x, rect.y)
        return pygame.Rect(int(x), int(y), max(1, int(rect.w * zoom)),
                           max(1, int(rect.h * zoom)))
    except Exception:
        return rect


# ============================================================
# Internal engine steps
# ============================================================

def _fc_update_input(events):
    # edge = pressed this frame
    prev = set(_CTX._actions_down)
    _CTX._actions_edge = set()

    # If host passes events, we update from them.
    # If host passes None, we do not consume pygame.event.get().
    if events is None:
        events = []

    for ev in events:
        if ev.type == pygame.QUIT:
            _CTX.running = False

        elif ev.type == pygame.KEYDOWN:
            try:
                name = pygame.key.name(ev.key)
                name = _lower(name)
                # normalize common arrow names across pygame/Skulpt builds
                if "up" in name and "page" not in name:
                    name = "up"
                elif "down" in name and "page" not in name:
                    name = "down"
                elif "left" in name:
                    name = "left"
                elif "right" in name:
                    name = "right"
            except Exception:
                name = None
            if name:
                _CTX._keys_down.add(_lower(name))

        elif ev.type == pygame.KEYUP:
            try:
                name = pygame.key.name(ev.key)
            except Exception:
                name = None
            if name:
                n = _lower(name)
                if n in _CTX._keys_down:
                    _CTX._keys_down.remove(n)

        elif ev.type == pygame.MOUSEMOTION:
            _CTX.pointer_pos = ev.pos

        elif ev.type == pygame.MOUSEBUTTONDOWN:
            _CTX.pointer_down = True
            _CTX.pointer_pos = ev.pos

        elif ev.type == pygame.MOUSEBUTTONUP:
            _CTX.pointer_down = False
            _CTX.pointer_pos = ev.pos

    # virtual buttons update
    for b in _CTX.vbuttons:
        if not b.visible or not b.enabled:
            b.is_down = False
            continue
        if _CTX.pointer_down and b.rect.collidepoint(_CTX.pointer_pos[0], _CTX.pointer_pos[1]):
            b.is_down = True
        else:
            b.is_down = False

    # Disabled virtual buttons suppress their shared action from every source,
    # including keyboard bindings. Visibility alone does not disable keyboard.
    disabled_actions = set(b.action for b in _CTX.vbuttons if not b.enabled)

    # actions down from keyboard
    down = set()
    for action, keys in _CTX.bindings.items():
        if action in disabled_actions:
            continue
        for k in keys:
            if _lower(k) in _CTX._keys_down:
                down.add(action)
                break

    # actions down from virtual buttons
    for b in _CTX.vbuttons:
        if b.visible and b.enabled and b.is_down:
            down.add(b.action)

    _CTX._actions_down = down
    _CTX._actions_edge = down.difference(prev)

def _fc_tick_timers():
    generation = _CTX.scene_generation
    for te in list(_CTX.timers):
        if _CTX.scene_generation != generation or _CTX.paused or not _CTX.running:
            return
        te.t += _CTX.dt
        while te.t >= te.every:
            te.t -= te.every
            te.fn(_CTX)
            if _CTX.scene_generation != generation or _CTX.paused or not _CTX.running:
                return


def _fc_tick_entities():
    generation = _CTX.scene_generation
    _CTX._navigation_frame = getattr(_CTX, "_navigation_frame", 0) + 1
    # grid cooldown timers
    for e in list(_CTX.entities.values()):
        if _CTX.scene_generation != generation or _CTX.paused or not _CTX.running:
            return
        if (not e.alive or _CTX.entities.get(e.name) is not e or
                not _fc_entity_enabled(e)):
            continue
        if e.grid_t > 0.0:
            e.grid_t = max(0.0, e.grid_t - _CTX.dt)

    # integrate px velocities
    for e in list(_CTX.entities.values()):
        if _CTX.scene_generation != generation or _CTX.paused or not _CTX.running:
            return
        if (not e.alive or _CTX.entities.get(e.name) is not e or
                not _fc_entity_enabled(e)):
            continue
        if e.space == "px":
            if e.data.get("tile_collision") is not None:
                if e.data.get("platformer") is not None:
                    _fc_platformer_update(_CTX, e, _CTX.dt)
                platformer = e.data.get("platformer")
                was_grounded = bool(platformer is not None and
                                    platformer.get("grounded_after_move", False))
                if e.data.get("behavior") is not None:
                    _fc_behavior_update(_CTX, e, _CTX.dt)
                behavior = e.data.get("behavior")
                behavior_before = (e.x, e.y)
                behavior_requested = bool(behavior is not None and
                                          (e.vx != 0.0 or e.vy != 0.0))
                _fc_move_tile_entity(_CTX, e, _CTX.dt)
                if e.data.get("behavior") is not None:
                    _fc_behavior_after_move(_CTX, e, behavior_before,
                                            behavior_requested, _CTX.dt)
                if platformer is not None:
                    grounded = GROUNDED(e.name)
                    landed = grounded and not was_grounded
                    if grounded:
                        if landed:
                            platformer["jump_consumed"] = False
                            platformer["jump_active"] = False
                            platformer["jump_cut"] = False
                        platformer["coyote_left"] = platformer["coyote"]
                        if landed and platformer["buffer_left"] > 0.0:
                            _fc_platformer_jump(e, platformer)
                    platformer["land_pending"] = False
                    platformer["grounded_after_move"] = grounded
            else:
                if e.data.get("behavior") is not None:
                    _fc_behavior_update(_CTX, e, _CTX.dt)
                behavior = e.data.get("behavior")
                behavior_before = (e.x, e.y)
                behavior_requested = bool(behavior is not None and
                                          (e.vx != 0.0 or e.vy != 0.0))
                e.x += e.vx * _CTX.dt
                e.y += e.vy * _CTX.dt
                if e.data.get("behavior") is not None:
                    _fc_behavior_after_move(_CTX, e, behavior_before,
                                            behavior_requested, _CTX.dt)


def _fc_behavior_steer(e, target_x, target_y, speed, tolerance, dt):
    dx = target_x - e.x
    dy = target_y - e.y
    distance = math.sqrt(dx * dx + dy * dy)
    if distance <= tolerance:
        e.vx = 0.0
        e.vy = 0.0
        return True
    if dt <= 0.0:
        return False
    effective_speed = min(speed, distance / dt)
    e.vx = dx / distance * effective_speed
    e.vy = dy / distance * effective_speed
    return False


def _fc_behavior_update(ctx, e, dt):
    state = e.data.get("behavior")
    if state is None:
        return
    if state["kind"] in ("navigate", "follow_path"):
        _fc_behavior_navigation_update(ctx, e, state, dt)
        return
    if state["kind"] == "move_to":
        _fc_behavior_steer(e, state["target"][0], state["target"][1],
                           state["speed"], state["tolerance"], dt)
        return
    kind = state["kind"]
    if kind in ("chase", "flee"):
        target = ctx.entities.get(state["target"])
        if target is None or not target.alive:
            e.vx = 0.0
            e.vy = 0.0
            e.data.pop("behavior", None)
            return
        target_x, target_y = ctx._to_px_center(target)
        dx = (target_x - e.x if kind == "chase" else e.x - target_x)
        dy = (target_y - e.y if kind == "chase" else e.y - target_y)
        distance = math.sqrt(dx * dx + dy * dy)
        if kind == "chase":
            if ((state["radius"] is not None and distance > state["radius"]) or
                    (state["board"] is not None and
                     not CAN_SEE(e.name, target.name, state["board"]))):
                e.vx = 0.0
                e.vy = 0.0
                return
            if distance <= state["stop_distance"]:
                e.vx = 0.0
                e.vy = 0.0
                return
            if distance == 0.0 or dt <= 0.0:
                e.vx = 0.0
                e.vy = 0.0
                return
            remaining = distance - state["stop_distance"]
            effective_speed = min(state["speed"], remaining / dt)
            e.vx = dx / distance * effective_speed
            e.vy = dy / distance * effective_speed
            return
        if distance >= state["radius"] or (state["board"] is not None and
                not CAN_SEE(e.name, target.name, state["board"])):
            e.vx = 0.0
            e.vy = 0.0
            return
        if distance == 0.0:
            dx, dy = 1.0, 0.0
        else:
            dx, dy = dx / distance, dy / distance
        if dt <= 0.0:
            e.vx = 0.0
            e.vy = 0.0
            return
        effective_speed = min(state["speed"], (state["radius"] - distance) / dt)
        e.vx = dx * effective_speed
        e.vy = dy * effective_speed
        return
    if kind == "wander":
        if state["wait_left"] > 0.0:
            state["wait_left"] = max(0.0, state["wait_left"] - max(0.0, dt))
            e.vx = 0.0
            e.vy = 0.0
            return
        if state["target"] is None:
            found = False
            board = _fc_nav_board(state["board"]) if state["board"] is not None else None
            for attempt in range(4):
                angle_value = _fc_behavior_random(state)
                distance_value = _fc_behavior_random(state)
                angle = angle_value * 2.0 * math.pi
                distance = state["radius"] * math.sqrt(distance_value)
                target_x = state["origin_x"] + math.cos(angle) * distance
                target_y = state["origin_y"] + math.sin(angle) * distance
                if state["board"] is not None:
                    tile_x, tile_y = WORLD_TO_TILE(target_x, target_y)
                    if board is None or not TILE_WALKABLE(state["board"], tile_x, tile_y):
                        continue
                    start_x, start_y = WORLD_TO_TILE(e.x, e.y)
                    tile_size = float(ctx.tile)
                    origin_x = e.x / tile_size
                    origin_y = e.y / tile_size
                    dx = target_x / tile_size - origin_x
                    dy = target_y / tile_size - origin_y
                    distance_tiles = math.sqrt(dx * dx + dy * dy)
                    if (not board.in_bounds(start_x, start_y) or
                            _fc_sensor_dda(board, origin_x, origin_y, dx, dy,
                                           distance_tiles, set(),
                                           stop_cell=(tile_x, tile_y)) is not None):
                        continue
                state["target"] = (target_x, target_y)
                found = True
                break
            if not found:
                e.vx = 0.0
                e.vy = 0.0
                state["wait_left"] = 0.25
                return
        _fc_behavior_steer(e, state["target"][0], state["target"][1],
                           state["speed"], 1.0, dt)
        return
    if kind != "patrol":
        return
    if state["wait_left"] > 0.0:
        state["wait_left"] = max(0.0, state["wait_left"] - dt)
        e.vx = 0.0
        e.vy = 0.0
        return
    target = state["points"][state["index"]]
    _fc_behavior_steer(e, target[0], target[1], state["speed"],
                       state["tolerance"], dt)


def _fc_behavior_after_move(ctx, e, before=None, requested=False, dt=0.0):
    state = e.data.get("behavior")
    if state is None:
        return
    if state["kind"] in ("navigate", "follow_path"):
        _fc_behavior_navigation_after_move(ctx, e, state, before,
                                           requested, dt)
        return
    if state["kind"] == "wander":
        if (dt > 0.0 and requested and before is not None and
                e.x == before[0] and e.y == before[1]):
            state["target"] = None
            state["wait_left"] = 0.25
            e.vx = 0.0
            e.vy = 0.0
            return
        if state["target"] is None:
            return
        target_x, target_y = state["target"]
        dx, dy = target_x - e.x, target_y - e.y
        if math.sqrt(dx * dx + dy * dy) <= 1.0:
            e.vx = 0.0
            e.vy = 0.0
            state["target"] = None
            value = _fc_behavior_random(state)[0]
            state["wait_left"] = (state["wait_min"] +
                                   (state["wait_max"] - state["wait_min"]) * value)
        return
    if state["kind"] in ("chase", "flee"):
        return
    if state["kind"] == "move_to":
        target_x, target_y = state["target"]
    elif state["kind"] == "patrol":
        if state["wait_left"] > 0.0:
            return
        target_x, target_y = state["points"][state["index"]]
    else:
        return
    collision = e.data.get("tile_collision")
    if collision is not None:
        if ((e.vx > 0.0 and collision.get("right")) or
                (e.vx < 0.0 and collision.get("left")) or
                (e.vy > 0.0 and collision.get("bottom")) or
                (e.vy < 0.0 and collision.get("top"))):
            return
    dx = target_x - e.x
    dy = target_y - e.y
    if math.sqrt(dx * dx + dy * dy) > state["tolerance"]:
        return
    e.vx = 0.0
    e.vy = 0.0
    if state["kind"] == "move_to":
        e.data.pop("behavior", None)
        return
    points = state["points"]
    if state["pingpong"]:
        next_index = state["index"] + state["direction"]
        if next_index < 0 or next_index >= len(points):
            state["direction"] = -state["direction"]
            next_index = state["index"] + state["direction"]
        state["index"] = next_index
    else:
        state["index"] = (state["index"] + 1) % len(points)
    state["wait_left"] = state["wait"]


def _fc_nav_finish(e, status):
    e.vx = 0.0
    e.vy = 0.0
    e.data.pop("behavior", None)
    e.data["navigation_status"] = status


def _fc_nav_waypoint_free(state, current, waypoint):
    board_name = state["board"]
    x, y = current
    nx, ny = waypoint
    dx, dy = nx - x, ny - y
    if (abs(dx) > 1 or abs(dy) > 1 or (dx == 0 and dy == 0)):
        return True
    blocked = state["blocked"]
    if ((nx, ny) in blocked or not TILE_WALKABLE(board_name, nx, ny)):
        return False
    if dx != 0 and dy != 0:
        side_a = (x + dx, y)
        side_b = (x, y + dy)
        if (side_a in blocked or side_b in blocked or
                not TILE_WALKABLE(board_name, side_a[0], side_a[1]) or
                not TILE_WALKABLE(board_name, side_b[0], side_b[1])):
            return False
    return True


def _fc_nav_repath(ctx, e, state):
    start = TILE_POSITION(e.name)
    if start is None:
        return False
    path = FIND_PATH(state["board"], start, state["goal"],
                     diagonal=state["diagonal"], blocked=state["blocked"])
    if not path:
        return False
    old_path = state["path"]
    old_index = state["index"]
    if (old_index < len(old_path) and len(path) > 1 and
            old_path[old_index] == path[1]):
        return False
    state["path"] = list(path)
    state["index"] = 0
    state["repath_frame"] = getattr(ctx, "_navigation_frame", 0)
    state["stuck_time"] = 0.0
    state["last_progress_pos"] = (e.x, e.y)
    return True


def _fc_behavior_navigation_update(ctx, e, state, dt):
    if state["kind"] == "navigate":
        tile_board = _fc_nav_board(state["board"])
        if tile_board is None:
            _fc_nav_finish(e, "blocked")
            return
        while state["index"] < len(state["path"]):
            waypoint = state["path"][state["index"]]
            previous = (state["path"][state["index"] - 1]
                        if state["index"] > 0 else state["path"][0])
            if not _fc_nav_waypoint_free(state, previous, waypoint):
                if (state["repath"] and
                        state.get("repath_frame") != getattr(ctx, "_navigation_frame", 0) and
                        _fc_nav_repath(ctx, e, state)):
                    continue
                _fc_nav_finish(e, "blocked")
                return
            target_x, target_y = TILE_TO_WORLD(waypoint[0], waypoint[1])
            dx, dy = target_x - e.x, target_y - e.y
            if math.sqrt(dx * dx + dy * dy) <= state["tolerance"]:
                state["index"] += 1
                continue
            _fc_behavior_steer(e, target_x, target_y, state["speed"],
                               state["tolerance"], dt)
            return
        _fc_nav_finish(e, "arrived")
        return

    while state["index"] < len(state["path"]):
        waypoint = state["path"][state["index"]]
        target_x, target_y = TILE_TO_WORLD(waypoint[0], waypoint[1])
        dx, dy = target_x - e.x, target_y - e.y
        if math.sqrt(dx * dx + dy * dy) <= state["tolerance"]:
            state["index"] += 1
            continue
        _fc_behavior_steer(e, target_x, target_y, state["speed"],
                           state["tolerance"], dt)
        return
    _fc_nav_finish(e, "arrived")


def _fc_behavior_navigation_after_move(ctx, e, state, before,
                                       requested, dt):
    if before is None:
        return
    current_behavior = e.data.get("behavior")
    if current_behavior is None or current_behavior.get("kind") not in (
            "navigate", "follow_path"):
        return
    last_progress = state.get("last_progress_pos", before)
    dx = e.x - last_progress[0]
    dy = e.y - last_progress[1]
    progress = math.sqrt(dx * dx + dy * dy)
    if progress > 0.000001:
        state["stuck_time"] = 0.0
        state["last_progress_pos"] = (e.x, e.y)
    elif requested and dt > 0.0:
        state["stuck_time"] = state.get("stuck_time", 0.0) + dt
    else:
        state["stuck_time"] = 0.0
    if state.get("stuck_time", 0.0) >= 0.25:
        if (state["kind"] == "navigate" and state["repath"] and
                state.get("repath_frame") != getattr(ctx, "_navigation_frame", 0) and
                _fc_nav_repath(ctx, e, state)):
            return
        _fc_nav_finish(e, "blocked")
        return
    if state["index"] >= len(state["path"]):
        _fc_nav_finish(e, "arrived")
        return
    waypoint = state["path"][state["index"]]
    target_x, target_y = TILE_TO_WORLD(waypoint[0], waypoint[1])
    dx, dy = target_x - e.x, target_y - e.y
    if math.sqrt(dx * dx + dy * dy) <= state["tolerance"]:
        state["index"] += 1
        state["last_progress_pos"] = (e.x, e.y)
        state["stuck_time"] = 0.0
        if state["index"] >= len(state["path"]):
            _fc_nav_finish(e, "arrived")


def _fc_behavior_entity(name):
    e = _CTX.entities.get(name)
    if (e is None or not e.alive or e.space != "px" or
            e.data.get("platformer") is not None):
        return None
    return e


def _fc_behavior_random(state):
    state["random_state"] = (state["random_state"] * 25173 + 13849) % 65536
    return state["random_state"] / 65536.0


def _fc_behavior_numbers(values):
    try:
        result = tuple(float(value) for value in values)
    except (TypeError, ValueError, OverflowError):
        raise ValueError("behavior parameters must be finite numbers")
    if any(math.isnan(value) or math.isinf(value) for value in result):
        raise ValueError("behavior parameters must be finite numbers")
    return result


def _fc_behavior_board(board):
    if board is not None and _fc_nav_board(board) is None:
        return False
    return True


def CHASE(name, target, speed=100.0, radius=None, stop_distance=0.0,
          board=None):
    e = _fc_behavior_entity(name)
    if e is None:
        return False
    speed, stop_distance = _fc_behavior_numbers((speed, stop_distance))
    radius = None if radius is None else _fc_behavior_numbers((radius,))[0]
    if (speed <= 0.0 or stop_distance < 0.0 or
            (radius is not None and radius <= 0.0) or
            (radius is not None and stop_distance > radius)):
        raise ValueError("invalid chase parameters")
    target_entity = _CTX.entities.get(target)
    if target_entity is None or not target_entity.alive or target_entity is e:
        return False
    if not _fc_behavior_board(board):
        return False
    values = {"kind": "chase", "target": target, "speed": speed,
              "radius": radius, "stop_distance": stop_distance, "board": board}
    current = e.data.get("behavior")
    if current is not None and all(current.get(key) == value
                                   for key, value in values.items()):
        return True
    e.data["behavior"] = values
    e.data.pop("navigation_status", None)
    return True


def FLEE(name, target, speed=100.0, radius=200.0, board=None):
    e = _fc_behavior_entity(name)
    if e is None:
        return False
    speed, radius = _fc_behavior_numbers((speed, radius))
    if speed <= 0.0 or radius <= 0.0:
        raise ValueError("invalid flee parameters")
    target_entity = _CTX.entities.get(target)
    if target_entity is None or not target_entity.alive or target_entity is e:
        return False
    if not _fc_behavior_board(board):
        return False
    values = {"kind": "flee", "target": target, "speed": speed,
              "radius": radius, "board": board}
    current = e.data.get("behavior")
    if current is not None and all(current.get(key) == value
                                   for key, value in values.items()):
        return True
    e.data["behavior"] = values
    e.data.pop("navigation_status", None)
    return True


def WANDER(name, speed=60.0, radius=150.0, wait=(0.3, 1.5), seed=0,
           board=None):
    e = _fc_behavior_entity(name)
    if e is None:
        return False
    speed, radius = _fc_behavior_numbers((speed, radius))
    if speed <= 0.0 or radius <= 0.0:
        raise ValueError("invalid wander parameters")
    if not isinstance(wait, (list, tuple)) or len(wait) != 2:
        raise ValueError("wait must contain two numbers")
    wait_min, wait_max = _fc_behavior_numbers(wait)
    if wait_min < 0.0 or wait_max < wait_min:
        raise ValueError("invalid wait interval")
    try:
        seed_value = int(seed)
    except (TypeError, ValueError, OverflowError):
        raise ValueError("seed must be an integer")
    if not _fc_behavior_board(board):
        return False
    values = {"kind": "wander", "speed": speed, "radius": radius,
              "wait_min": wait_min, "wait_max": wait_max,
              "seed": seed_value, "board": board}
    current = e.data.get("behavior")
    if current is not None and all(current.get(key) == value
                                   for key, value in values.items()):
        return True
    values.update({"origin_x": e.x, "origin_y": e.y, "target": None,
                   "wait_left": 0.0, "random_state": seed_value % 65536})
    e.data["behavior"] = values
    e.data.pop("navigation_status", None)
    return True


def MOVE_TO(name, x, y, speed=100.0, tolerance=1.0):
    e = _CTX.entities.get(name)
    if e is None or not e.alive or e.space != "px":
        return False
    try:
        target = (float(x), float(y))
        speed = float(speed)
        tolerance = float(tolerance)
    except (TypeError, ValueError, OverflowError):
        raise ValueError("behavior parameters must be finite numbers")
    values = (target[0], target[1], speed, tolerance)
    if (any(math.isnan(value) or math.isinf(value) for value in values) or
            speed <= 0.0 or tolerance < 0.0):
        raise ValueError("invalid behavior parameter")
    if e.data.get("platformer") is not None:
        return False
    current = e.data.get("behavior")
    if (current is not None and current.get("kind") == "move_to" and
            current.get("target") == target and current.get("speed") == speed and
            current.get("tolerance") == tolerance):
        return True
    e.data["behavior"] = {"kind": "move_to", "target": target,
                          "speed": speed, "tolerance": tolerance}
    e.data.pop("navigation_status", None)
    return True


def PATROL(name, points, speed=100.0, pingpong=False, wait=0.0,
           tolerance=1.0):
    e = _CTX.entities.get(name)
    if e is None or not e.alive or e.space != "px":
        return False
    try:
        speed = float(speed)
        wait = float(wait)
        tolerance = float(tolerance)
    except (TypeError, ValueError, OverflowError):
        raise ValueError("behavior parameters must be finite numbers")
    if (any(math.isnan(value) or math.isinf(value)
            for value in (speed, wait, tolerance)) or
            speed <= 0.0 or wait < 0.0 or tolerance < 0.0):
        raise ValueError("invalid behavior parameter")
    if not isinstance(points, (list, tuple)) or len(points) < 2:
        raise ValueError("points must contain at least two coordinates")
    prepared = []
    try:
        for point in points:
            if not isinstance(point, (list, tuple)) or len(point) != 2:
                raise ValueError("each waypoint must contain two coordinates")
            waypoint = (float(point[0]), float(point[1]))
            if any(math.isnan(value) or math.isinf(value) for value in waypoint):
                raise ValueError("waypoint coordinates must be finite")
            prepared.append(waypoint)
    except (TypeError, ValueError, OverflowError):
        raise ValueError("invalid waypoint")
    if e.data.get("platformer") is not None:
        return False
    pingpong = bool(pingpong)
    current = e.data.get("behavior")
    if (current is not None and current.get("kind") == "patrol" and
            current.get("points") == prepared and current.get("speed") == speed and
            current.get("tolerance") == tolerance and
            current.get("pingpong") == pingpong and current.get("wait") == wait):
        return True
    e.data["behavior"] = {"kind": "patrol", "points": prepared,
                          "index": 0, "direction": 1, "speed": speed,
                          "tolerance": tolerance, "pingpong": pingpong,
                          "wait": wait, "wait_left": 0.0}
    e.data.pop("navigation_status", None)
    return True


def STOP_BEHAVIOR(name):
    e = _CTX.entities.get(name)
    if e is None or not e.alive:
        return False
    had_behavior = e.data.get("behavior") is not None
    e.data.pop("behavior", None)
    e.data.pop("navigation_status", None)
    e.vx = 0.0
    e.vy = 0.0
    return had_behavior


def BEHAVIOR(name):
    e = _CTX.entities.get(name)
    if e is None or not e.alive:
        return None
    state = e.data.get("behavior")
    return None if state is None else state.get("kind")


def _fc_animation_read(e, prop):
    if prop == "angle":
        return gfx.get_angle(e)
    if prop == "scale":
        return gfx.get_scale(e)
    return getattr(e, prop)


def _fc_animation_write(e, prop, value):
    if prop == "angle":
        gfx.set_angle(e, value)
    elif prop == "scale":
        gfx.set_scale(e, value)
    else:
        setattr(e, prop, value)


def _fc_ease(mode, t):
    t = max(0.0, min(1.0, t))
    if mode == "linear":
        return t
    if mode == "ease_in":
        return t * t
    if mode == "ease_out":
        return 1.0 - (1.0 - t) * (1.0 - t)
    if mode == "ease_in_out":
        return t * t * (3.0 - 2.0 * t)
    if mode == "sine":
        return 0.5 - 0.5 * math.cos(math.pi * t)
    if mode == "bounce":
        n = 7.5625
        d = 2.75
        if t < 1.0 / d:
            return n * t * t
        elif t < 2.0 / d:
            t -= 1.5 / d
            return n * t * t + 0.75
        elif t < 2.5 / d:
            t -= 2.25 / d
            return n * t * t + 0.9375
        else:
            t -= 2.625 / d
            return n * t * t + 0.984375
    raise ValueError("unknown easing: %s" % mode)


def ANIMATE(name, prop, target, duration, easing="linear", repeat=False,
            pingpong=False):
    e = _CTX.entities.get(name)
    if e is None or not e.alive:
        return False
    if prop not in ("x", "y", "vx", "vy", "angle", "scale"):
        raise ValueError("unknown animation property: %s" % prop)
    if easing not in ("linear", "ease_in", "ease_out", "ease_in_out",
                      "sine", "bounce"):
        raise ValueError("unknown easing: %s" % easing)
    target = float(target)
    duration = float(duration)
    if duration < 0.0:
        raise ValueError("duration must be non-negative")
    if prop == "scale" and target <= 0.0:
        raise ValueError("scale target must be positive")
    if prop in ("angle", "scale") and gfx is None:
        return False
    start = float(_fc_animation_read(e, prop))
    key = (name, prop)
    if duration == 0.0:
        _fc_animation_write(e, prop, target)
        _CTX.animations.pop(key, None)
        return True
    _CTX.animations[key] = {
        "name": name, "prop": prop, "start": start, "target": target,
        "duration": duration, "elapsed": 0.0, "easing": easing,
        "repeat": bool(repeat), "pingpong": bool(pingpong), "entity": e
    }
    return True


def STOP_ANIMATION(name, prop=None):
    removed = False
    if prop is not None:
        return _CTX.animations.pop((name, prop), None) is not None
    for key in list(_CTX.animations.keys()):
        if key[0] == name:
            del _CTX.animations[key]
            removed = True
    return removed


def IS_ANIMATING(name, prop=None):
    if prop is not None:
        return (name, prop) in _CTX.animations
    for key in _CTX.animations:
        if key[0] == name:
            return True
    return False


def _fc_apply_frame(e, animation, index):
    if animation["current_index"] == index:
        return
    if animation["kind"] == "gfx":
        gfx.set_gfx(e, animation["frames"][index])
    else:
        e.sprite = animation["frames"][index]
        e.sprite_center = animation["center"]
    animation["current_index"] = index


def ANIMATE_GFX(name, frames, fps=8.0, repeat=True, pingpong=False):
    e = _CTX.entities.get(name)
    if e is None or not e.alive:
        return False
    if not _is_list(frames) or not frames:
        raise ValueError("frames must be a non-empty list or tuple")
    fps = float(fps)
    if fps <= 0.0:
        raise ValueError("fps must be greater than zero")
    if gfx is None or not hasattr(gfx, "set_gfx"):
        return False

    prepared = []
    for frame in frames:
        if not _is_list(frame):
            raise ValueError("each GFX frame must be a list or tuple")
        frame_parts = list(frame)
        for part in frame_parts:
            if not isinstance(part, dict):
                raise ValueError("GFX frames must contain part dictionaries")
        prepared.append(frame_parts)

    if len(prepared) == 1:
        gfx.set_gfx(e, prepared[0])
        _CTX.frame_animations.pop(name, None)
        return True

    animation = {
        "entity": e, "kind": "gfx", "frames": prepared, "fps": fps,
        "elapsed": 0.0, "repeat": bool(repeat), "pingpong": bool(pingpong),
        "current_index": None
    }
    gfx.set_gfx(e, prepared[0])
    animation["current_index"] = 0
    _CTX.frame_animations[name] = animation
    return True


def ANIMATE_SPRITE(name, frames, fps=8.0, repeat=True, pingpong=False,
                   center=True):
    e = _CTX.entities.get(name)
    if e is None or not e.alive:
        return False
    if not _is_list(frames) or not frames:
        raise ValueError("frames must be a non-empty list or tuple")
    fps = float(fps)
    if fps <= 0.0:
        raise ValueError("fps must be greater than zero")

    prepared = []
    for spec in frames:
        image = _CTX._load_image(spec)
        if image is None:
            return False
        prepared.append(image)

    if len(prepared) == 1:
        e.sprite = prepared[0]
        e.sprite_center = bool(center)
        if hasattr(e, "data") and e.data is not None:
            e.data.pop("gfx", None)
        _CTX.frame_animations.pop(name, None)
        return True

    animation = {
        "entity": e, "kind": "sprite", "frames": prepared, "fps": fps,
        "elapsed": 0.0, "repeat": bool(repeat), "pingpong": bool(pingpong),
        "current_index": None, "center": bool(center)
    }
    e.sprite = prepared[0]
    e.sprite_center = bool(center)
    if hasattr(e, "data") and e.data is not None:
        e.data.pop("gfx", None)
    animation["current_index"] = 0
    _CTX.frame_animations[name] = animation
    return True


def STOP_FRAMES(name):
    return _CTX.frame_animations.pop(name, None) is not None


def IS_PLAYING(name):
    return name in _CTX.frame_animations


def _fc_update_frame_animations(ctx):
    if not ctx.frame_animations:
        return
    dt = max(0.0, ctx.dt)
    generation = ctx.scene_generation
    for name in list(ctx.frame_animations.keys()):
        if ctx.scene_generation != generation or ctx.paused or not ctx.running:
            return
        animation = ctx.frame_animations.get(name)
        if animation is None:
            continue
        e = ctx.entities.get(name)
        if e is None or e is not animation["entity"] or not e.alive:
            ctx.frame_animations.pop(name, None)
            continue
        if not _fc_entity_enabled(e):
            continue

        animation["elapsed"] += dt
        n = len(animation["frames"])
        step = int(animation["elapsed"] * animation["fps"])
        complete = False
        if animation["repeat"] and animation["pingpong"]:
            period = 2 * (n - 1)
            animation["elapsed"] = animation["elapsed"] % (float(period) / animation["fps"])
            phase = step % period
            index = phase if phase < n else period - phase
        elif animation["repeat"]:
            animation["elapsed"] = animation["elapsed"] % (float(n) / animation["fps"])
            index = step % n
        elif animation["pingpong"]:
            period = 2 * (n - 1)
            if step < n:
                index = step
            elif step < period:
                index = period - step
            else:
                index = 0
            if step >= period + 1:
                complete = True
        else:
            index = min(step, n - 1)
            if step >= n:
                complete = True

        _fc_apply_frame(e, animation, index)
        if complete:
            ctx.frame_animations.pop(name, None)


def _fc_update_animations(ctx):
    if not ctx.animations:
        return
    dt = max(0.0, ctx.dt)
    generation = ctx.scene_generation
    for key in list(ctx.animations.keys()):
        if ctx.scene_generation != generation or ctx.paused or not ctx.running:
            return
        anim = ctx.animations.get(key)
        if anim is None:
            continue
        e = ctx.entities.get(anim["name"])
        if e is None or e is not anim["entity"] or not e.alive:
            ctx.animations.pop(key, None)
            continue
        if not _fc_entity_enabled(e):
            continue
        anim["elapsed"] += dt
        duration = anim["duration"]
        elapsed = anim["elapsed"]
        complete = False
        if anim["repeat"] and anim["pingpong"]:
            cycle = 2.0 * duration
            elapsed = elapsed % cycle
            anim["elapsed"] = elapsed
            phase = elapsed / duration
            t = phase if phase <= 1.0 else 2.0 - phase
        elif anim["repeat"]:
            anim["elapsed"] = elapsed % duration
            t = anim["elapsed"] / duration
        elif anim["pingpong"]:
            if elapsed >= 2.0 * duration:
                complete = True
                value = anim["start"]
            elif elapsed <= duration:
                t = elapsed / duration
            else:
                t = 2.0 - elapsed / duration
        else:
            if elapsed >= duration:
                complete = True
                value = anim["target"]
            else:
                t = min(1.0, elapsed / duration)
        if not complete:
            factor = _fc_ease(anim["easing"], t)
            value = anim["start"] + (anim["target"] - anim["start"]) * factor
        _fc_animation_write(e, anim["prop"], value)
        if complete:
            ctx.animations.pop(key, None)

def _fc_run_rules():
    generation = _CTX.scene_generation
    for fn in list(_CTX.rules):
        if (_CTX.scene_generation != generation or _CTX.paused or
                not _CTX.running or _CTX.transition is not None):
            return
        fn(_CTX)
        if (_CTX.scene_generation != generation or _CTX.paused or
                not _CTX.running or _CTX.transition is not None):
            return


def RULE(handler):
    if isinstance(handler, basestring):
        fn = _CTX.fn.get(handler)
        if fn:
            _CTX.rules.append(fn)
            return fn
        return None
    _CTX.rules.append(handler)
    return handler


def PAUSE_RULE(handler):
    if isinstance(handler, basestring):
        fn = _CTX.fn.get(handler)
        if fn:
            _CTX.pause_rules.append(fn)
            return fn
        return None
    _CTX.pause_rules.append(handler)
    return handler


def _fc_run_collisions():
    generation = _CTX.scene_generation
    for (ta, tb, handler) in list(_CTX.collisions):
        if _CTX.scene_generation != generation or _CTX.paused or not _CTX.running:
            return
        A = _CTX.all_tag(ta)
        B = _CTX.all_tag(tb)
        if not A or not B:
            continue
        for a in A:
            if _CTX.scene_generation != generation or _CTX.paused or not _CTX.running:
                return
            for b in B:
                if _CTX.scene_generation != generation or _CTX.paused or not _CTX.running:
                    return
                if a is b:
                    continue
                if (_CTX.entities.get(a.name) is not a or
                        _CTX.entities.get(b.name) is not b or
                        not a.alive or not b.alive or
                        not _fc_entity_enabled(a) or
                        not _fc_entity_enabled(b)):
                    continue
                if _CTX._collide(a, b):
                    if (_CTX.entities.get(a.name) is not a or
                            _CTX.entities.get(b.name) is not b or
                            not a.alive or not b.alive or
                            not _fc_entity_enabled(a) or
                            not _fc_entity_enabled(b)):
                        continue
                    h = handler
                    if isinstance(handler, basestring):
                        h = _CTX.fn.get(handler)
                    if h:
                        h(_CTX, a, b)
                        if (_CTX.scene_generation != generation or
                                _CTX.paused or not _CTX.running):
                            return

def _fc_render(screen):
    # clear
    try:
        screen.fill(_CTX.bg)
    except Exception:
        pass

    if gfx is not None and _CTX.background_spec is not None:
        try:
            gfx._draw_background(screen, _CTX)
        except Exception:
            pass

    if gfx is not None and hasattr(gfx, "_draw_tilemap"):
        for name in list(_CTX._tilemap_order):
            board = _CTX.boards.get(name)
            if board is not None and board.tile_visible and board.tileset is not None:
                try:
                    gfx._draw_tilemap(screen, _CTX, board)
                except Exception:
                    pass

    if _CTX.trails:
        for name in list(_CTX.trail_order):
            entry = _CTX.trails.get(name)
            if entry is not None and entry["visible"]:
                entry["trail"].draw(screen, _CTX)

    # zones (debug)
    if _CTX.debug:
        for z in _CTX.zones.values():
            try:
                pygame.draw.rect(screen, (50,90,50), _fc_camera_rect(_CTX, z.rect), 1)
            except Exception:
                pass

    # entities
    for e in list(_CTX.entities.values()):
        if (not e.alive or _CTX.entities.get(e.name) is not e or
                not _fc_entity_visible(e)):
            continue
        cx, cy = _CTX._to_px_center(e)

        if gfx is not None and hasattr(e, "data") and e.data and e.data.get("gfx"):
            try:
                gfx.draw_entity(screen, _CTX, e)
            except Exception:
                pass
        elif e.sprite:
            try:
                cx, cy = _CTX._world_to_screen(cx, cy)
                sprite = e.sprite
                zoom = _safe_float(getattr(_CTX, "camera_zoom", 1.0), 1.0) if getattr(_CTX, "camera_enabled", False) else 1.0
                if zoom != 1.0:
                    try:
                        if hasattr(pygame, "transform") and hasattr(pygame.transform, "scale"):
                            original = e.sprite.get_rect()
                            sprite = pygame.transform.scale(e.sprite, (max(1, int(original.width * zoom)), max(1, int(original.height * zoom))))
                    except Exception:
                        sprite = e.sprite
                r = sprite.get_rect()
                if e.sprite_center:
                    r.center = (int(cx), int(cy))
                else:
                    r.topleft = (int(cx), int(cy))
                screen.blit(sprite, r)
            except Exception:
                pass
        else:
            # fallback collider rect
            try:
                rr = _CTX._aabb_px(e)
                pygame.draw.rect(screen, (200,200,200), _fc_camera_rect(_CTX, rr), 1)
            except Exception:
                pass

        if _CTX.debug:
            try:
                rr = _CTX._aabb_px(e)
                pygame.draw.rect(screen, (120,120,255), _fc_camera_rect(_CTX, rr), 1)
            except Exception:
                pass

    # Visual effects sit above scene entities and below virtual buttons/UI.
    if gfx is not None and hasattr(gfx, "draw_effects"):
        gfx.draw_effects(screen, _CTX)

    # virtual buttons UI  (WICHTIG: ausserhalb der entities-loop!)
    for b in _CTX.vbuttons:
        if not b.visible:
            continue

        st = b.style
        if not st:
            st = {}

        # Defaults: white border/text like before, but with semi-transparent background
        # NOTE: pygame in some envs may ignore alpha on draw.rect; we still keep RGBA for compatibility.
        bg = st.get("bg", (0, 0, 0, 120))                 # semi-transparent black
        border = st.get("border", (255, 255, 255, 255))   # white
        fg = st.get("fg", st.get("color", (255, 255, 255, 255)))

        border_w = _safe_int(st.get("border_w", 2), 2)
        font_size = _safe_int(st.get("font", 20), 20)
        # VBUTTON style: icon selects a vector symbol; min_font and padding
        # control the smallest text size and the text's inner margin.
        min_font = max(1, _safe_int(st.get("min_font", 10), 10))
        padding = max(0, _safe_int(st.get("padding", 4), 4))

        # background
        try:
            if bg is not None:
                pygame.draw.rect(screen, bg, b.rect, 0)  # fill
        except Exception:
            pass

        # outline
        try:
            if border is not None and border_w > 0:
                pygame.draw.rect(screen, border, b.rect, border_w)  # outline
        except Exception:
            pass

        # Icons use only pygame.draw primitives, so they do not depend on fonts.
        icon = st.get("icon")
        known_icons = ("plus", "minus", "left", "right", "up", "down",
                       "play", "pause", "stop", "reset", "step", "check", "close")
        if icon is None and isinstance(b.label, basestring):
            icon_labels = {"+": "plus", "-": "minus", "−": "minus",
                           "←": "left", "→": "right", "↑": "up", "↓": "down",
                           "▶": "play", "►": "play"}
            icon = icon_labels.get(b.label.strip())
        if isinstance(icon, basestring):
            icon = icon.lower()
        if icon in known_icons:
            try:
                # Keep a proportional margin and center all geometry in the button.
                cx = b.rect.x + b.rect.w // 2
                cy = b.rect.y + b.rect.h // 2
                unit = max(1, min(b.rect.w, b.rect.h) * 2 // 5)
                thick = max(1, unit // 5)
                if icon in ("plus", "minus"):
                    pygame.draw.line(screen, fg, (cx-unit//2, cy), (cx+unit//2, cy), thick)
                    if icon == "plus":
                        pygame.draw.line(screen, fg, (cx, cy-unit//2), (cx, cy+unit//2), thick)
                elif icon in ("left", "right", "up", "down"):
                    vectors = {"left": (-1, 0), "right": (1, 0), "up": (0, -1), "down": (0, 1)}
                    dx, dy = vectors[icon]
                    tip = (cx + dx*unit//2, cy + dy*unit//2)
                    pygame.draw.line(screen, fg, (cx-dx*unit//2, cy-dy*unit//2), tip, thick)
                    pygame.draw.line(screen, fg, tip, (tip[0]-dx*unit//2-dy*unit//2, tip[1]-dy*unit//2+dx*unit//2), thick)
                    pygame.draw.line(screen, fg, tip, (tip[0]-dx*unit//2+dy*unit//2, tip[1]-dy*unit//2-dx*unit//2), thick)
                elif icon == "play":
                    pygame.draw.polygon(screen, fg, [(cx-unit//2, cy-unit//2), (cx+unit//2, cy), (cx-unit//2, cy+unit//2)], 0)
                elif icon == "pause":
                    pygame.draw.rect(screen, fg, pygame.Rect(cx-unit//2, cy-unit//2, max(1, unit//3), unit), 0)
                    pygame.draw.rect(screen, fg, pygame.Rect(cx+unit//6, cy-unit//2, max(1, unit//3), unit), 0)
                elif icon == "stop":
                    pygame.draw.rect(screen, fg, pygame.Rect(cx-unit//2, cy-unit//2, unit, unit), 0)
                elif icon == "reset":
                    pygame.draw.arc(screen, fg, pygame.Rect(cx-unit//2, cy-unit//2, unit, unit), 0.5, 5.5, thick)
                    pygame.draw.polygon(screen, fg, [(cx-unit//2, cy-unit//2), (cx-unit//2+thick*3, cy-unit//2), (cx-unit//2, cy-unit//2+thick*3)], 0)
                elif icon == "step":
                    pygame.draw.polygon(screen, fg, [(cx-unit//2, cy-unit//2), (cx+unit//4, cy), (cx-unit//2, cy+unit//2)], 0)
                    pygame.draw.line(screen, fg, (cx+unit//2, cy-unit//2), (cx+unit//2, cy+unit//2), thick)
                elif icon == "check":
                    pygame.draw.line(screen, fg, (cx-unit//2, cy), (cx-unit//8, cy+unit//3), thick)
                    pygame.draw.line(screen, fg, (cx-unit//8, cy+unit//3), (cx+unit//2, cy-unit//2), thick)
                else:  # close
                    pygame.draw.line(screen, fg, (cx-unit//2, cy-unit//2), (cx+unit//2, cy+unit//2), thick)
                    pygame.draw.line(screen, fg, (cx-unit//2, cy+unit//2), (cx+unit//2, cy-unit//2), thick)
                continue
            except Exception:
                pass

        # Text is measured from the rendered surface, shrunk to fit, then
        # ellipsized at the minimum font. Coordinates are centered in the button.
        label = b.label
        if label:
            try:
                available_w = max(0, b.rect.w - 2*padding)
                available_h = max(0, b.rect.h - 2*padding)
                size = max(min_font, font_size)
                font = pygame.font.Font(None, size)
                surf = font.render(str(label), 1, fg)
                sw, sh = surf.get_size()
                while size > min_font and (sw > available_w or sh > available_h):
                    size -= 1
                    font = pygame.font.Font(None, size)
                    surf = font.render(str(label), 1, fg)
                    sw, sh = surf.get_size()
                if sw > available_w:
                    text = str(label)
                    ellipsis = "..."
                    while text and font.render(text + ellipsis, 1, fg).get_size()[0] > available_w:
                        text = text[:-1]
                    text = text + ellipsis
                    surf = font.render(text, 1, fg)
                    sw, sh = surf.get_size()
                if sw <= available_w and sh <= available_h:
                    screen.blit(surf, (b.rect.x + (b.rect.w-sw)//2, b.rect.y + (b.rect.h-sh)//2))
            except Exception:
                pass

    # debug HUD
    if _CTX.debug:
        _CTX._draw_text(screen, "frameCraft  scene=%s  dt=%.3f  ents=%d" %
                        (_CTX.scene, _CTX.dt, len(_CTX.entities)), 8, 8, 18)

    # UI on top
    if ui is not None:
        try:
            ui.UI_DRAW(screen, _CTX)
        except Exception:
            pass
# ============================================================
# Public English DSL
# ============================================================

def GAME(title, window=(800,600), fps=60, tile=32, background=(16,16,16), debug=False):
    _CTX.title = title
    _CTX.window = window
    _CTX.fps = fps
    _CTX.tile = tile
    _CTX.bg = background
    _CTX.debug = bool(debug)

def ASSET_RESOLVER(fn):
    _CTX.asset_resolver = fn
    return fn

def SCENE(name, **vars_):
    # Set current scene name & default vars template (cloned on build)
    _CTX.scene = name
    _CTX.vars = dict(vars_)

def SCENE_BUILD(name):
    # decorator
    def deco(fn):
        _SCENES[name] = fn
        return fn
    return deco


def CAMERA(x=None, y=None, zoom=None):
    if zoom is not None and float(zoom) <= 0.0:
        raise ValueError("camera zoom must be positive")
    if not _CTX.camera_enabled:
        _CTX.camera_x = _CTX.window[0] / 2.0
        _CTX.camera_y = _CTX.window[1] / 2.0
        _CTX.camera_zoom = 1.0
        _CTX.camera_enabled = True
    if x is not None:
        _CTX.camera_x = float(x)
    if y is not None:
        _CTX.camera_y = float(y)
    if zoom is not None:
        _CTX.camera_zoom = float(zoom)
        _CTX.camera_zoom_start = _CTX.camera_zoom
        _CTX.camera_zoom_target = _CTX.camera_zoom
        _CTX.camera_zoom_duration = 0.0
        _CTX.camera_zoom_elapsed = 0.0
    _fc_camera_clamp(_CTX)


def CAMERA_MOVE(dx, dy):
    if not _CTX.camera_enabled:
        CAMERA()
    _CTX.camera_x += float(dx)
    _CTX.camera_y += float(dy)
    _fc_camera_clamp(_CTX)


def CAMERA_FOLLOW(name, smooth=0.0, deadzone=(0,0), offset=(0,0), axis="both"):
    try:
        smooth_value = float(smooth)
        if smooth_value < 0.0:
            raise ValueError("camera follow smooth must be nonnegative")
        if not _is_list(deadzone) or len(deadzone) != 2:
            raise ValueError("camera follow deadzone must contain two values")
        deadzone_value = (float(deadzone[0]), float(deadzone[1]))
        if deadzone_value[0] < 0.0 or deadzone_value[1] < 0.0:
            raise ValueError("camera follow deadzone values must be nonnegative")
        if not _is_list(offset) or len(offset) != 2:
            raise ValueError("camera follow offset must contain two values")
        offset_value = (float(offset[0]), float(offset[1]))
        if axis not in ("both", "x", "y"):
            raise ValueError("camera follow axis must be 'both', 'x', or 'y'")
    except (TypeError, OverflowError):
        raise ValueError("invalid camera follow parameters")

    if not _CTX.camera_enabled:
        CAMERA()
    _CTX.camera_follow_name = name
    _CTX.camera_follow_smooth = smooth_value
    _CTX.camera_follow_deadzone = deadzone_value
    _CTX.camera_follow_offset = offset_value
    _CTX.camera_follow_axis = axis


def CAMERA_UNFOLLOW():
    _CTX.camera_follow_name = None


def CAMERA_ZOOM(zoom):
    CAMERA(zoom=zoom)


def CAMERA_SHAKE(strength=8.0, duration=0.3):
    try:
        strength_value = float(strength)
        duration_value = float(duration)
        if strength_value < 0.0 or duration_value < 0.0:
            raise ValueError("camera shake values must be nonnegative")
    except (TypeError, OverflowError):
        raise ValueError("invalid camera shake parameters")

    if strength_value == 0.0 or duration_value == 0.0:
        _CTX.camera_shake_strength = 0.0
        _CTX.camera_shake_duration = 0.0
        _CTX.camera_shake_elapsed = 0.0
        _CTX.camera_shake_x = 0.0
        _CTX.camera_shake_y = 0.0
        return

    if not _CTX.camera_enabled:
        CAMERA()
    _CTX.camera_shake_strength = strength_value
    _CTX.camera_shake_duration = duration_value
    _CTX.camera_shake_elapsed = 0.0
    _CTX.camera_shake_x = 0.0
    _CTX.camera_shake_y = 0.0


def CAMERA_ZOOM_TO(zoom, duration=0.5):
    try:
        zoom_value = float(zoom)
        duration_value = float(duration)
        if zoom_value <= 0.0 or duration_value < 0.0:
            raise ValueError("camera zoom must be positive and duration nonnegative")
    except (TypeError, OverflowError):
        raise ValueError("invalid camera zoom parameters")

    if not _CTX.camera_enabled:
        CAMERA()
    if duration_value == 0.0:
        _CTX.camera_zoom = zoom_value
        _CTX.camera_zoom_start = zoom_value
        _CTX.camera_zoom_target = zoom_value
        _CTX.camera_zoom_duration = 0.0
        _CTX.camera_zoom_elapsed = 0.0
        _fc_camera_clamp(_CTX)
        return

    _CTX.camera_zoom_start = _CTX.camera_zoom
    _CTX.camera_zoom_target = zoom_value
    _CTX.camera_zoom_duration = duration_value
    _CTX.camera_zoom_elapsed = 0.0


def CAMERA_STOP_EFFECTS():
    _CTX.camera_shake_strength = 0.0
    _CTX.camera_shake_duration = 0.0
    _CTX.camera_shake_elapsed = 0.0
    _CTX.camera_shake_x = 0.0
    _CTX.camera_shake_y = 0.0
    _CTX.camera_zoom_start = _CTX.camera_zoom
    _CTX.camera_zoom_target = _CTX.camera_zoom
    _CTX.camera_zoom_duration = 0.0
    _CTX.camera_zoom_elapsed = 0.0


def CAMERA_BOUNDS(x, y, width, height):
    x = float(x)
    y = float(y)
    width = float(width)
    height = float(height)
    if width <= 0.0 or height <= 0.0:
        raise ValueError("camera bounds width and height must be positive")
    if not _CTX.camera_enabled:
        CAMERA()
    _CTX.camera_bounds = (x, y, width, height)
    _fc_camera_clamp(_CTX)


def CAMERA_CLEAR_BOUNDS():
    _CTX.camera_bounds = None


def CAMERA_RESET():
    _fc_camera_reset(_CTX)


def CAMERA_POSITION():
    if not _CTX.camera_enabled:
        return (_CTX.window[0] / 2.0, _CTX.window[1] / 2.0)
    return (_CTX.camera_x, _CTX.camera_y)


def WORLD_TO_SCREEN(x, y):
    return _CTX._world_to_screen(x, y)


def SCREEN_TO_WORLD(x, y):
    return _CTX._screen_to_world(x, y)

def REGISTER(name, fn):
    _CTX.fn[name] = fn


def TRAIL(name, trail):
    if gfx is None or not isinstance(trail, gfx.Trail):
        raise ValueError("trail must be a frameCraftGFX.Trail")
    if name not in _CTX.trails:
        _CTX.trail_order.append(name)
    _CTX.trails[name] = {"trail": trail, "visible": True}
    return trail


def TRAIL_REMOVE(name):
    if name not in _CTX.trails:
        return False
    del _CTX.trails[name]
    _CTX.trail_order.remove(name)
    return True


def TRAIL_SHOW(name, visible=True):
    entry = _CTX.trails.get(name)
    if entry is None:
        return False
    entry["visible"] = bool(visible)
    return True

def BIND(action, keys):
    if not _is_list(keys):
        keys = [keys]
    _CTX.bindings[action] = [_lower(k) for k in keys]

def VBUTTON(name, action, rect, label="", visible=True, style=None):
    # rect in px (x,y,w,h)
    r = pygame.Rect(_safe_int(rect[0]), _safe_int(rect[1]), _safe_int(rect[2]), _safe_int(rect[3]))
    b = VirtualButton(name, action, r, label, style=style, visible=visible)
    _CTX.vbuttons.append(b)
    return b

def VBUTTON_SHOW(name, visible=True):
    for b in _CTX.vbuttons:
        if b.name == name:
            b.visible = bool(visible)
            return b
    return None

def VBUTTON_ENABLE(name, enabled=True):
    """Enable or disable a virtual button without changing its visibility."""
    for b in _CTX.vbuttons:
        if b.name == name:
            b.enabled = bool(enabled)
            if not b.enabled:
                b.is_down = False
            return b
    return None

def ENTITY(name, pos=(0,0), tag="", space="px"):
    e = Entity(name, pos[0], pos[1], tag)
    e.space = space
    _CTX._add_entity(e)
    return e

def SPRITE(name, image, center=True):
    e = _CTX.E(name)
    if not e:
        return None
    e.sprite = _CTX._load_image(image)
    e.sprite_center = bool(center)
    return e

def RECT(name, w, h, solid=False, trigger=False):
    e = _CTX.E(name)
    if not e:
        return None
    e.w = int(w); e.h = int(h)
    e.solid = bool(solid); e.trigger = bool(trigger)
    return e

def TILE_RECT(name, w_tiles, h_tiles, solid=False, trigger=False):
    e = _CTX.E(name)
    if not e:
        return None
    e.w = int(w_tiles) * _CTX.tile
    e.h = int(h_tiles) * _CTX.tile
    e.solid = bool(solid); e.trigger = bool(trigger)
    return e

def VEL(name, vx, vy):
    e = _CTX.E(name)
    if not e:
        return None
    e.vx = float(vx); e.vy = float(vy)
    return e

def GRID_COOLDOWN(name, seconds):
    e = _CTX.E(name)
    if not e:
        return None
    e.grid_cd = float(seconds)
    return e

def GRID_STEP(name, dx, dy):
    _CTX.grid_step(name, dx, dy)


def _fc_entity_enabled(e):
    return bool(e.data.get("_fc_enabled", True))


def _fc_entity_visible(e):
    return bool(e.data.get("_fc_visible", True))


def EXISTS(name):
    e = _CTX.entities.get(name)
    return bool(e is not None and e.alive)


def SHOW(name, visible=True):
    e = _CTX.entities.get(name)
    if e is None or not e.alive:
        return False
    e.data["_fc_visible"] = bool(visible)
    return True


def VISIBLE(name):
    e = _CTX.entities.get(name)
    if e is None or not e.alive:
        return False
    return _fc_entity_visible(e)


def ENABLE(name, enabled=True):
    e = _CTX.entities.get(name)
    if e is None or not e.alive:
        return False
    e.data["_fc_enabled"] = bool(enabled)
    return True


def ENABLED(name):
    e = _CTX.entities.get(name)
    if e is None or not e.alive:
        return False
    return _fc_entity_enabled(e)


def DESTROY(name):
    e = _CTX.entities.get(name)
    if e is None or not e.alive:
        return False
    for key in list(_CTX.animations.keys()):
        if key[0] == name and _CTX.animations[key].get("entity") is e:
            del _CTX.animations[key]
    animation = _CTX.frame_animations.get(name)
    if animation is not None and animation.get("entity") is e:
        del _CTX.frame_animations[name]
    _CTX._remove_entity(name)
    return True

def EVERY(seconds, handler):
    if isinstance(handler, basestring):
        fn = _CTX.fn.get(handler)
    else:
        fn = handler
    if fn:
        te = TimerEvent(seconds, fn)
        _CTX.timers.append(te)
        return te
    return None

def ON_COLLIDE(tagA, tagB, handler):
    c = (tagA, tagB, handler)
    _CTX.collisions.append(c)
    return c

def ZONE(name, rect, tag="", trigger=True):
    r = pygame.Rect(_safe_int(rect[0]), _safe_int(rect[1]), _safe_int(rect[2]), _safe_int(rect[3]))
    z = Zone(name, r, tag, bool(trigger))
    _CTX.zones[name] = z
    return z

def BOARD(name, w, h, default=0):
    b = GridBoard(w, h, default)
    _CTX.boards[name] = b
    return b

def BOARD_GET(name, x, y, default=None):
    b = _CTX.boards.get(name)
    if not b: return default
    return b.get(x,y,default)

def BOARD_SET(name, x, y, value):
    b = _CTX.boards.get(name)
    if not b: return
    b.set(x,y,value)

def BOARD_FILL(name, value):
    b = _CTX.boards.get(name)
    if not b: return
    b.fill(value)


def _tile_default_defs():
    definitions = {}
    entries = (
        (".", False, "floor", False),
        (" ", False, "empty", False),
        ("#", True, "wall", False),
        ("=", False, "platform", True),
        ("~", True, "water", False),
        ("^", False, "hazard", False),
        ("H", False, "ladder", False),
        ("D", True, "door", False),
        ("d", False, "door_open", False),
        ("S", False, "switch", False),
        ("C", False, "coin", False),
        ("K", False, "key", False),
        ("T", False, "chest", False),
        ("P", False, "player", False),
        ("E", False, "enemy", False),
        ("G", False, "goal", False),
    )
    for symbol, solid, kind, one_way in entries:
        definitions[symbol] = {
            "solid": solid,
            "kind": kind,
            "one_way": one_way,
        }
    return definitions


def _tilemap_get(name):
    board = _CTX.boards.get(name)
    if board is None or board.tile_defs is None:
        return None
    return board


def _tile_definition(board, symbol):
    definition = board.tile_defs.get(symbol)
    if definition is None:
        return {"solid": False, "kind": "custom", "one_way": False}
    return definition


def _fc_move_tile_entity(ctx, e, dt):
    state = e.data.get("tile_collision")
    if state is None:
        return
    state["left"] = False
    state["right"] = False
    state["top"] = False
    state["bottom"] = False
    board = _tilemap_get(state["board"])
    if board is None:
        return

    tile = float(ctx.tile)
    eps = 0.000001
    half_w = float(e.w) / 2.0
    half_h = float(e.h) / 2.0

    def blocked(col, row, one_way_down=False):
        if col < 0 or row < 0 or col >= board.w or row >= board.h:
            return True
        definition = _tile_definition(board, board.cells[row][col])
        return bool(definition["solid"] or
                    (one_way_down and definition["one_way"]))

    dx = float(e.vx) * float(dt)
    dy = float(e.vy) * float(dt)

    if dx > 0.0:
        old_right = float(e.x) + half_w
        new_right = old_right + dx
        first = int(math.floor((old_right - eps) / tile)) + 1
        last = int(math.floor((new_right + eps) / tile))
        row_min = int(math.floor((float(e.y) - half_h + eps) / tile))
        row_max = int(math.floor((float(e.y) + half_h - eps) / tile))
        hit = False
        for col in range(first, last + 1):
            for row in range(row_min, row_max + 1):
                if blocked(col, row):
                    e.x = col * tile - half_w
                    e.vx = 0.0
                    state["right"] = True
                    hit = True
                    break
            if hit:
                break
        if not hit:
            e.x += dx
    elif dx < 0.0:
        old_left = float(e.x) - half_w
        new_left = old_left + dx
        first = int(math.floor((old_left + eps) / tile)) - 1
        last = int(math.floor((new_left - eps) / tile))
        row_min = int(math.floor((float(e.y) - half_h + eps) / tile))
        row_max = int(math.floor((float(e.y) + half_h - eps) / tile))
        hit = False
        for col in range(first, last - 1, -1):
            for row in range(row_min, row_max + 1):
                if blocked(col, row):
                    e.x = (col + 1) * tile + half_w
                    e.vx = 0.0
                    state["left"] = True
                    hit = True
                    break
            if hit:
                break
        if not hit:
            e.x += dx

    if dy > 0.0:
        old_bottom = float(e.y) + half_h
        new_bottom = old_bottom + dy
        first = int(math.floor((old_bottom - eps) / tile)) + 1
        last = int(math.floor((new_bottom + eps) / tile))
        col_min = int(math.floor((float(e.x) - half_w + eps) / tile))
        col_max = int(math.floor((float(e.x) + half_w - eps) / tile))
        hit = False
        for row in range(first, last + 1):
            for col in range(col_min, col_max + 1):
                if blocked(col, row, old_bottom <= row * tile + eps):
                    e.y = row * tile - half_h
                    e.vy = 0.0
                    state["bottom"] = True
                    hit = True
                    break
            if hit:
                break
        if not hit:
            e.y += dy
    elif dy < 0.0:
        old_top = float(e.y) - half_h
        new_top = old_top + dy
        first = int(math.floor((old_top + eps) / tile)) - 1
        last = int(math.floor((new_top - eps) / tile))
        col_min = int(math.floor((float(e.x) - half_w + eps) / tile))
        col_max = int(math.floor((float(e.x) + half_w - eps) / tile))
        hit = False
        for row in range(first, last - 1, -1):
            for col in range(col_min, col_max + 1):
                if blocked(col, row):
                    e.y = (row + 1) * tile + half_h
                    e.vy = 0.0
                    state["top"] = True
                    hit = True
                    break
            if hit:
                break
        if not hit:
            e.y += dy

    left = float(e.x) - half_w
    right = float(e.x) + half_w
    top = float(e.y) - half_h
    bottom = float(e.y) + half_h
    row_min = int(math.floor((top + eps) / tile))
    row_max = int(math.floor((bottom - eps) / tile))
    col_min = int(math.floor((left + eps) / tile))
    col_max = int(math.floor((right - eps) / tile))

    boundary = int(round(left / tile))
    if abs(left - boundary * tile) <= eps:
        for row in range(row_min, row_max + 1):
            if blocked(boundary - 1, row):
                state["left"] = True
                break
    boundary = int(round(right / tile))
    if abs(right - boundary * tile) <= eps:
        for row in range(row_min, row_max + 1):
            if blocked(boundary, row):
                state["right"] = True
                break
    boundary = int(round(top / tile))
    if abs(top - boundary * tile) <= eps:
        for col in range(col_min, col_max + 1):
            if blocked(col, boundary - 1):
                state["top"] = True
                break
    boundary = int(round(bottom / tile))
    if abs(bottom - boundary * tile) <= eps:
        for col in range(col_min, col_max + 1):
            if blocked(col, boundary) or (
                    0 <= col < board.w and 0 <= boundary < board.h and
                    bool(_tile_definition(board, board.cells[boundary][col])["one_way"])):
                state["bottom"] = True
                break


def TILE_COLLISION(name, board=None):
    e = _CTX.entities.get(name)
    if e is None or not e.alive:
        return False
    if board is None:
        e.data.pop("tile_collision", None)
        return True
    if (e.space != "px" or e.w <= 0 or e.h <= 0 or
            _tilemap_get(board) is None):
        return False
    e.data["tile_collision"] = {
        "board": board, "left": False, "right": False,
        "top": False, "bottom": False,
    }
    return True


def _fc_tile_contact(name, side):
    e = _CTX.entities.get(name)
    if e is None or not e.alive:
        return False
    state = e.data.get("tile_collision")
    if state is None:
        return False
    if _tilemap_get(state["board"]) is None:
        state["left"] = state["right"] = False
        state["top"] = state["bottom"] = False
        return False
    return bool(state[side])


def GROUNDED(name):
    return _fc_tile_contact(name, "bottom")


def _fc_platformer_jump(e, state):
    if not (GROUNDED(e.name) or state["coyote_left"] > 0.0 or
            state["climbing"]):
        return False
    e.vy = -state["jump"]
    state["coyote_left"] = 0.0
    state["buffer_left"] = 0.0
    state["climbing"] = False
    state["jump_active"] = True
    state["jump_cut"] = False
    state["jump_consumed"] = True
    state["land_pending"] = False
    state["grounded_after_move"] = False
    collision = e.data.get("tile_collision")
    if collision is not None:
        collision["bottom"] = False
    return True


def _fc_platformer_ladder(state, e, include_below=False):
    tile = float(_CTX.tile)
    points = ((e.x, e.y), (e.x, e.y + float(e.h) / 2.0 - 0.000001))
    if include_below:
        points += ((e.x, e.y + float(e.h) / 2.0 + 0.000001),)
    for px, py in points:
        col, row = WORLD_TO_TILE(px, py)
        if include_below and py > e.y + float(e.h) / 2.0:
            row += 1
        if TILE_KIND(state["board"], col, row) == "ladder":
            return True
    return False


def _fc_platformer_update(ctx, e, dt):
    state = e.data.get("platformer")
    if state is None:
        return
    dt = max(0.0, float(dt))
    grounded = GROUNDED(e.name)
    if state.get("grounded_after_move", False) and not grounded:
        state["land_pending"] = True
    state["grounded_after_move"] = False
    if state.get("land_pending", False):
        state["jump_consumed"] = False
        state["jump_active"] = False
        state["jump_cut"] = False
        state["coyote_left"] = state["coyote"]
    if grounded and not state["jump_consumed"]:
        state["coyote_left"] = state["coyote"]
    elif not grounded and not state["jump_consumed"]:
        state["coyote_left"] = max(0.0, state["coyote_left"] - dt)

    state["buffer_left"] = max(0.0, state["buffer_left"] - dt)
    actions = state["actions"]
    if state["controls"]:
        left = ctx.down(actions["left"])
        right = ctx.down(actions["right"])
        if left and not right:
            e.vx = -state["speed"]
        elif right and not left:
            e.vx = state["speed"]
        else:
            e.vx = 0.0

        jump_edge = ctx.pressed(actions["jump"])
        if jump_edge:
            if _fc_platformer_jump(e, state):
                state["jump_manual"] = False
                state["jump_active"] = True
            else:
                state["buffer_left"] = state["buffer"]

        if (state["jump_active"] and not state["jump_manual"] and
                not state["jump_cut"] and e.vy < 0.0 and
                not ctx.down(actions["jump"])):
            e.vy *= 0.45
            state["jump_cut"] = True

        ladder_here = _fc_platformer_ladder(state, e)
        up = ctx.down(actions["up"])
        down = ctx.down(actions["down"])
        ladder_for_down = (down and _fc_platformer_ladder(state, e, True))
        if state["jump_active"]:
            state["climbing"] = False
        elif state["climbing"] and not ladder_here:
            state["climbing"] = False
        elif (ladder_here or ladder_for_down) and (up != down) and not state["jump_manual"]:
            state["climbing"] = True
        elif not ladder_here:
            state["climbing"] = False
        if state["climbing"] and (ladder_here or ladder_for_down):
            if up and not down:
                e.vy = -state["climb"]
            elif down and not up:
                e.vy = state["climb"]
            else:
                e.vy = 0.0

    if e.vy >= 0.0:
        state["jump_active"] = False
        state["jump_manual"] = False
    if not state["climbing"]:
        e.vy = min(e.vy + state["gravity"] * dt, state["max_fall"])


def PLATFORMER(name, board, speed=220.0, gravity=900.0, jump=420.0,
               max_fall=900.0, climb=150.0, coyote=0.10, buffer=0.12,
               controls=True, actions=None):
    values = (speed, gravity, jump, max_fall, climb, coyote, buffer)
    try:
        values = tuple(float(value) for value in values)
    except (TypeError, ValueError, OverflowError):
        raise ValueError("platformer numeric parameters must be finite numbers")
    speed, gravity, jump, max_fall, climb, coyote, buffer = values
    if (speed < 0.0 or gravity < 0.0 or jump <= 0.0 or max_fall <= 0.0 or
            climb < 0.0 or coyote < 0.0 or buffer < 0.0 or
            any(math.isnan(value) or math.isinf(value) for value in values)):
        raise ValueError("invalid platformer parameter")
    e = _CTX.entities.get(name)
    if (e is None or not e.alive or e.space != "px" or e.w <= 0 or e.h <= 0 or
            _tilemap_get(board) is None):
        return False
    merged = {"left": "left", "right": "right", "jump": "jump",
              "up": "up", "down": "down"}
    if actions is not None:
        if not isinstance(actions, dict):
            raise ValueError("actions must be a dictionary")
        merged.update(actions)
    if not TILE_COLLISION(name, board):
        return False
    if e.data.get("behavior") is not None:
        STOP_BEHAVIOR(name)
    e.data["platformer"] = {
        "board": board, "speed": speed, "gravity": gravity, "jump": jump,
        "max_fall": max_fall, "climb": climb, "coyote": coyote,
        "buffer": buffer, "controls": bool(controls), "actions": merged,
        "coyote_left": 0.0, "buffer_left": 0.0, "climbing": False,
        "jump_active": False, "jump_cut": False, "jump_consumed": False,
        "jump_manual": False, "land_pending": False,
        "grounded_after_move": False,
    }
    e.data.pop("navigation_status", None)
    return True


def JUMP(name):
    e = _CTX.entities.get(name)
    if e is None or not e.alive or not _fc_entity_enabled(e):
        return False
    state = e.data.get("platformer")
    if state is None:
        return False
    result = _fc_platformer_jump(e, state)
    if result:
        state["jump_manual"] = True
    return result


def ON_LADDER(name):
    e = _CTX.entities.get(name)
    if e is None or not e.alive:
        return False
    state = e.data.get("platformer")
    if state is None:
        return False
    return bool(state["climbing"] or _fc_platformer_ladder(state, e))


def PLATFORMER_STOP(name):
    e = _CTX.entities.get(name)
    if e is None or not e.alive or e.data.get("platformer") is None:
        return False
    del e.data["platformer"]
    return True


def TOUCHING_WALL(name, side=None):
    if side is None:
        return (_fc_tile_contact(name, "left") or
                _fc_tile_contact(name, "right"))
    if side not in ("left", "right"):
        raise ValueError("side must be 'left' or 'right'")
    return _fc_tile_contact(name, side)


def TOUCHING_CEILING(name):
    return _fc_tile_contact(name, "top")


def TILEMAP(name, rows):
    if not isinstance(rows, (list, tuple)) or not rows:
        raise ValueError("rows must be a non-empty list or tuple")
    if any(not isinstance(row, basestring) or not row for row in rows):
        raise ValueError("each row must be a non-empty string")
    width = len(rows[0])
    if width <= 0 or any(len(row) != width for row in rows):
        raise ValueError("all rows must have the same positive length")

    board = GridBoard(width, len(rows), ".")
    board.tile_defs = _tile_default_defs()
    for y, row in enumerate(rows):
        for x, symbol in enumerate(row):
            board.set(x, y, symbol)
    _CTX.boards[name] = board
    return board


def TILE_DEFINE(name, symbol, solid=False, kind="floor", one_way=False):
    if not isinstance(symbol, basestring) or len(symbol) != 1:
        raise ValueError("symbol must be a one-character string")
    if not isinstance(kind, basestring) or not kind:
        raise ValueError("kind must be a non-empty string")
    solid = bool(solid)
    one_way = bool(one_way)
    if solid and one_way:
        raise ValueError("a tile cannot be both solid and one-way")
    board = _tilemap_get(name)
    if board is None:
        return False
    board.tile_defs[symbol] = {
        "solid": solid,
        "kind": kind,
        "one_way": one_way,
    }
    board.tile_graphics.pop(kind, None)
    return True


def TILESET(name, style="classic"):
    board = _tilemap_get(name)
    if board is None:
        return False
    if style not in ("classic", "dungeon", "nature", "industrial", "space"):
        raise ValueError("unknown tileset style: %s" % style)
    board.tileset = style
    board.tile_visible = True
    board.tile_graphics = {}
    board.tile_graphics_size = None
    if name in _CTX._tilemap_order:
        _CTX._tilemap_order.remove(name)
    _CTX._tilemap_order.append(name)
    return True


def TILEMAP_SHOW(name, visible=True):
    board = _tilemap_get(name)
    if board is None:
        return False
    if visible and board.tileset is None:
        board.tileset = "classic"
        board.tile_graphics = {}
        board.tile_graphics_size = None
    board.tile_visible = bool(visible)
    if board.tile_visible:
        if name in _CTX._tilemap_order:
            _CTX._tilemap_order.remove(name)
        _CTX._tilemap_order.append(name)
    return True


def TILE_GET(name, x, y, default=None):
    board = _tilemap_get(name)
    if board is None or not board.in_bounds(x, y):
        return default
    return board.get(x, y)


def TILE_SET(name, x, y, symbol):
    if not isinstance(symbol, basestring) or len(symbol) != 1:
        raise ValueError("symbol must be a one-character string")
    board = _tilemap_get(name)
    if board is None or not board.in_bounds(x, y):
        return False
    board.set(x, y, symbol)
    return True


def TILE_SIZE(name):
    board = _tilemap_get(name)
    if board is None:
        return None
    return (board.w, board.h)


def TILE_FIND(name, symbol):
    board = _tilemap_get(name)
    if board is None:
        return []
    found = []
    for y in range(board.h):
        for x in range(board.w):
            if board.cells[y][x] == symbol:
                found.append((x, y))
    return found


def TILE_SOLID(name, x, y):
    board = _tilemap_get(name)
    if board is None or not board.in_bounds(x, y):
        return True
    return bool(_tile_definition(board, board.cells[y][x])["solid"])


def TILE_WALKABLE(name, x, y):
    board = _tilemap_get(name)
    if board is None or not board.in_bounds(x, y):
        return False
    return not bool(_tile_definition(board, board.cells[y][x])["solid"])


def _fc_nav_board(board):
    if isinstance(board, basestring):
        return _tilemap_get(board)
    if board is not None and getattr(board, "tile_defs", None) is not None:
        return board
    return None


def _fc_nav_blocked(blocked):
    if blocked is None:
        return set()
    result = set()
    try:
        for pos in blocked:
            result.add(_fc_nav_cell(pos, "blocked cell"))
    except (TypeError, IndexError):
        raise ValueError("blocked must contain integer coordinate pairs")
    return result


def _fc_nav_integer(value):
    integer_types = (int,)
    try:
        integer_types += (long,)
    except NameError:
        pass
    return isinstance(value, integer_types)


def _fc_nav_cell(value, label):
    if (not isinstance(value, (list, tuple)) or len(value) != 2 or
            not _fc_nav_integer(value[0]) or
            not _fc_nav_integer(value[1])):
        raise ValueError("%s must be an integer (x, y) pair" % label)
    return (int(value[0]), int(value[1]))


def _fc_nav_neighbors(board, x, y, diagonal, blocked):
    if board is None or not board.in_bounds(x, y):
        return []
    board_name = None
    for name, candidate in _CTX.boards.items():
        if candidate is board:
            board_name = name
            break
    if board_name is None:
        return []
    if (x, y) in blocked or not TILE_WALKABLE(board_name, x, y):
        return []
    directions = ((0, -1), (1, 0), (0, 1), (-1, 0))
    if diagonal:
        directions += ((1, -1), (1, 1), (-1, 1), (-1, -1))
    result = []
    for dx, dy in directions:
        nx, ny = x + dx, y + dy
        if ((nx, ny) in blocked or
                not TILE_WALKABLE(board_name, nx, ny)):
            continue
        if dx != 0 and dy != 0:
            side_a = (x + dx, y)
            side_b = (x, y + dy)
            if (side_a in blocked or side_b in blocked or
                    not TILE_WALKABLE(board_name, side_a[0], side_a[1]) or
                    not TILE_WALKABLE(board_name, side_b[0], side_b[1])):
                continue
        result.append((nx, ny))
    return result


def NEIGHBORS(board, x, y, diagonal=False, blocked=None):
    tile_board = _fc_nav_board(board)
    if tile_board is None:
        return []
    blocked_set = _fc_nav_blocked(blocked)
    return _fc_nav_neighbors(tile_board, x, y, bool(diagonal), blocked_set)


def _fc_path_push(heap, item):
    heap.append(item)
    index = len(heap) - 1
    while index > 0:
        parent = (index - 1) // 2
        if heap[parent][:3] <= heap[index][:3]:
            break
        heap[parent], heap[index] = heap[index], heap[parent]
        index = parent


def _fc_path_pop(heap):
    first = heap[0]
    last = heap.pop()
    if heap:
        heap[0] = last
        index = 0
        size = len(heap)
        while True:
            left = index * 2 + 1
            right = left + 1
            smallest = index
            if left < size and heap[left][:3] < heap[smallest][:3]:
                smallest = left
            if right < size and heap[right][:3] < heap[smallest][:3]:
                smallest = right
            if smallest == index:
                break
            heap[index], heap[smallest] = heap[smallest], heap[index]
            index = smallest
    return first


def FIND_PATH(board, start, goal, diagonal=False, blocked=None):
    tile_board = _fc_nav_board(board)
    if tile_board is None:
        return []
    board_name = board
    if not isinstance(board_name, basestring):
        board_name = None
        for name, candidate in _CTX.boards.items():
            if candidate is tile_board:
                board_name = name
                break
        if board_name is None:
            return []
    start = (int(start[0]), int(start[1]))
    goal = (int(goal[0]), int(goal[1]))
    blocked_set = _fc_nav_blocked(blocked)
    if (not tile_board.in_bounds(start[0], start[1]) or
            not tile_board.in_bounds(goal[0], goal[1]) or
            start in blocked_set or goal in blocked_set or
            not TILE_WALKABLE(board_name, start[0], start[1]) or
            not TILE_WALKABLE(board_name, goal[0], goal[1])):
        return []
    if start == goal:
        return [start]
    diagonal = bool(diagonal)

    def heuristic(x, y):
        dx = abs(goal[0] - x)
        dy = abs(goal[1] - y)
        if diagonal:
            return 10 * max(dx, dy) + 4 * min(dx, dy)
        return 10 * (dx + dy)

    open_list = []
    closed = set()
    came_from = {}
    g_score = {start: 0}
    sequence_number = 0
    start_h = heuristic(start[0], start[1])
    _fc_path_push(open_list, (start_h, start_h, sequence_number,
                              start[0], start[1], 0))
    while open_list:
        entry = _fc_path_pop(open_list)
        x, y, current_g = entry[3], entry[4], entry[5]
        current = (x, y)
        if current_g != g_score.get(current) or current in closed:
            continue
        if current == goal:
            path = [goal]
            while path[-1] != start:
                path.append(came_from[path[-1]])
            path.reverse()
            return path
        closed.add(current)
        for neighbor in _fc_nav_neighbors(tile_board, x, y, diagonal,
                                          blocked_set):
            if neighbor in closed:
                continue
            dx = abs(neighbor[0] - x)
            dy = abs(neighbor[1] - y)
            tentative_g = current_g + (14 if dx and dy else 10)
            if tentative_g < g_score.get(neighbor, float("inf")):
                came_from[neighbor] = current
                g_score[neighbor] = tentative_g
                sequence_number += 1
                h = heuristic(neighbor[0], neighbor[1])
                _fc_path_push(open_list, (tentative_g + h, h,
                                          sequence_number, neighbor[0],
                                          neighbor[1], tentative_g))
    return []


def FOLLOW_PATH(name, path, speed=100.0):
    e = _fc_behavior_entity(name)
    if e is None:
        return False
    speed = _fc_behavior_numbers((speed,))[0]
    if speed <= 0.0:
        raise ValueError("speed must be positive")
    if not isinstance(path, (list, tuple)):
        raise ValueError("path must be a list or tuple")
    if not path:
        return False
    prepared = [_fc_nav_cell(point, "waypoint") for point in path]
    current = e.data.get("behavior")
    if (current is not None and current.get("kind") == "follow_path" and
            current.get("path") == prepared and current.get("speed") == speed):
        return True
    e.data["behavior"] = {
        "kind": "follow_path", "path": list(prepared), "index": 0,
        "speed": speed, "tolerance": 0.5, "stuck_time": 0.0,
        "last_progress_pos": (e.x, e.y), "repath_frame": None,
    }
    e.data.pop("navigation_status", None)
    e.data["navigation_status"] = "moving"
    return True


def NAVIGATE(name, board, goal, speed=100.0, diagonal=False,
             blocked=None, repath=True):
    e = _fc_behavior_entity(name)
    if e is None:
        return False
    speed = _fc_behavior_numbers((speed,))[0]
    if speed <= 0.0:
        raise ValueError("speed must be positive")
    if e.data.get("platformer") is not None:
        return False
    tile_board = _fc_nav_board(board)
    if tile_board is None:
        return False
    goal = _fc_nav_cell(goal, "goal")
    board_name = board
    if not isinstance(board_name, basestring):
        board_name = None
        for candidate_name, candidate in _CTX.boards.items():
            if candidate is tile_board:
                board_name = candidate_name
                break
        if board_name is None:
            return False
    blocked_set = _fc_nav_blocked(blocked)
    diagonal = bool(diagonal)
    repath = bool(repath)
    current = e.data.get("behavior")
    if (current is not None and current.get("kind") == "navigate" and
            current.get("board") == board_name and
            current.get("goal") == goal and current.get("speed") == speed and
            current.get("diagonal") == diagonal and
            current.get("blocked") == blocked_set and
            current.get("repath") == repath):
        return True
    start = TILE_POSITION(name)
    if start is None:
        return False
    path = FIND_PATH(board_name, start, goal, diagonal=diagonal,
                     blocked=blocked_set)
    if not path:
        e.data.pop("behavior", None)
        e.vx = 0.0
        e.vy = 0.0
        e.data["navigation_status"] = "blocked"
        return False
    e.data["behavior"] = {
        "kind": "navigate", "board": board_name, "goal": goal,
        "path": list(path), "index": 0, "speed": speed,
        "diagonal": diagonal, "blocked": set(blocked_set),
        "repath": repath, "tolerance": 0.5, "stuck_time": 0.0,
        "last_progress_pos": (e.x, e.y), "repath_frame": None,
    }
    e.data.pop("navigation_status", None)
    e.data["navigation_status"] = "moving"
    return True


def NAVIGATION_STATUS(name):
    e = _CTX.entities.get(name)
    if e is None or not e.alive:
        return None
    return e.data.get("navigation_status")


def DISTANCE(name_a, name_b):
    entity_a = _CTX.entities.get(name_a)
    entity_b = _CTX.entities.get(name_b)
    if (entity_a is None or not entity_a.alive or
            entity_b is None or not entity_b.alive):
        return None
    ax, ay = _CTX._to_px_center(entity_a)
    bx, by = _CTX._to_px_center(entity_b)
    dx, dy = bx - ax, by - ay
    return math.sqrt(dx * dx + dy * dy)


def _fc_sensor_blocked(board, x, y, blocked):
    if not board.in_bounds(x, y):
        return (True, None, "boundary", True)
    symbol = board.get(x, y)
    kind = _tile_definition(board, symbol)["kind"]
    if (x, y) in blocked:
        return (True, symbol, "blocked", False)
    # TILE_SOLID is the canonical solid-tile semantic; one-way tiles are
    # explicitly excluded for sensing even where a tile definition is solid.
    definition = _tile_definition(board, symbol)
    solid = bool(definition["solid"]) and not bool(definition.get("one_way", False))
    return (solid, symbol, kind, False)


def _fc_sensor_dda(board, origin_x, origin_y, dx, dy, max_distance,
                   blocked, check_start=True, stop_cell=None):
    """Trace continuous tile-space coordinates; return first obstacle hit."""
    if board is None:
        return None
    length = math.sqrt(dx * dx + dy * dy)
    if length == 0.0:
        return None
    dir_x, dir_y = dx / length, dy / length
    cell_x, cell_y = int(math.floor(origin_x)), int(math.floor(origin_y))
    if not board.in_bounds(cell_x, cell_y):
        return {"x": cell_x, "y": cell_y, "tile": None, "kind": "boundary",
                "distance": 0.0, "point": (origin_x, origin_y), "normal": (0, 0)}
    is_blocked, symbol, kind, boundary = _fc_sensor_blocked(
        board, cell_x, cell_y, blocked)
    if check_start and is_blocked:
        return {"x": cell_x, "y": cell_y, "tile": symbol, "kind": kind,
                "distance": 0.0, "point": (origin_x, origin_y), "normal": (0, 0)}

    step_x = 1 if dir_x > 0 else (-1 if dir_x < 0 else 0)
    step_y = 1 if dir_y > 0 else (-1 if dir_y < 0 else 0)
    delta_x = abs(1.0 / dir_x) if step_x else float("inf")
    delta_y = abs(1.0 / dir_y) if step_y else float("inf")
    next_x = (cell_x + 1.0 if step_x > 0 else float(cell_x))
    next_y = (cell_y + 1.0 if step_y > 0 else float(cell_y))
    side_x = ((next_x - origin_x) / dir_x) if step_x else float("inf")
    side_y = ((next_y - origin_y) / dir_y) if step_y else float("inf")

    while True:
        if (step_x and step_y and
                abs(side_x - side_y) <= 0.000001):
            distance = side_x
            if distance > max_distance:
                return None
            nx, ny = cell_x + step_x, cell_y + step_y
            if stop_cell is not None and (nx, ny) == stop_cell:
                return None
            sides = ((nx, cell_y, (-step_x, 0)),
                     (cell_x, ny, (0, -step_y)))
            side_results = []
            for sx, sy, normal in sides:
                hit, tile, hit_kind, is_boundary = _fc_sensor_blocked(
                    board, sx, sy, blocked)
                side_results.append((hit, sx, sy, tile, hit_kind,
                                     is_boundary, normal))
            # X-neighbor wins if both orthogonal cells block.
            for result in side_results:
                if result[0]:
                    hit, hx, hy, tile, hit_kind, is_boundary, normal = result
                    return {"x": hx, "y": hy, "tile": tile, "kind": hit_kind,
                            "distance": distance,
                            "point": (origin_x + dir_x * distance,
                                      origin_y + dir_y * distance),
                            "normal": (-step_x, -step_y) if not is_boundary and
                            side_results[0][0] and side_results[1][0] else normal}
            cell_x, cell_y = nx, ny
            hit, tile, hit_kind, is_boundary = _fc_sensor_blocked(
                board, cell_x, cell_y, blocked)
            if hit:
                return {"x": cell_x, "y": cell_y, "tile": tile,
                        "kind": hit_kind, "distance": distance,
                        "point": (origin_x + dir_x * distance,
                                  origin_y + dir_y * distance),
                        "normal": (-step_x, -step_y)}
            side_x += delta_x
            side_y += delta_y
        elif side_x < side_y:
            distance = side_x
            if distance > max_distance:
                return None
            cell_x += step_x
            if stop_cell is not None and (cell_x, cell_y) == stop_cell:
                return None
            hit, tile, hit_kind, is_boundary = _fc_sensor_blocked(
                board, cell_x, cell_y, blocked)
            if hit:
                return {"x": cell_x, "y": cell_y, "tile": tile,
                        "kind": hit_kind, "distance": distance,
                        "point": (origin_x + dir_x * distance,
                                  origin_y + dir_y * distance),
                        "normal": (-step_x, 0)}
            side_x += delta_x
        else:
            distance = side_y
            if distance > max_distance:
                return None
            cell_y += step_y
            if stop_cell is not None and (cell_x, cell_y) == stop_cell:
                return None
            hit, tile, hit_kind, is_boundary = _fc_sensor_blocked(
                board, cell_x, cell_y, blocked)
            if hit:
                return {"x": cell_x, "y": cell_y, "tile": tile,
                        "kind": hit_kind, "distance": distance,
                        "point": (origin_x + dir_x * distance,
                                  origin_y + dir_y * distance),
                        "normal": (0, -step_y)}
            side_y += delta_y


def TILE_RAYCAST(board, start, direction, max_distance=100.0, blocked=None):
    tile_board = _fc_nav_board(board)
    if max_distance < 0:
        raise ValueError("max_distance must be non-negative")
    if direction[0] == 0 and direction[1] == 0:
        raise ValueError("direction must be non-zero")
    if tile_board is None:
        return None
    x, y = start
    if (int(x) != x or int(y) != y or
            not tile_board.in_bounds(int(x), int(y))):
        return None
    x, y = int(x), int(y)
    return _fc_sensor_dda(tile_board, x + 0.5, y + 0.5,
                          float(direction[0]), float(direction[1]),
                          float(max_distance), _fc_nav_blocked(blocked))


def LINE_OF_SIGHT(board, start, goal, blocked=None):
    tile_board = _fc_nav_board(board)
    if tile_board is None:
        return False
    try:
        sx, sy = start
        gx, gy = goal
        if any(int(v) != v for v in (sx, sy, gx, gy)):
            return False
        sx, sy, gx, gy = int(sx), int(sy), int(gx), int(gy)
    except (TypeError, ValueError, IndexError):
        return False
    blocked_set = _fc_nav_blocked(blocked)
    for x, y in ((sx, sy), (gx, gy)):
        if (not tile_board.in_bounds(x, y) or (x, y) in blocked_set or
                TILE_SOLID(board, x, y)):
            return False
    if (sx, sy) == (gx, gy):
        return True
    dx, dy = gx - sx, gy - sy
    distance = math.sqrt(dx * dx + dy * dy)
    hit = _fc_sensor_dda(tile_board, sx + 0.5, sy + 0.5, dx, dy,
                         distance, blocked_set, stop_cell=(gx, gy))
    return hit is None


def IN_RANGE(name_a, name_b, radius):
    if radius < 0:
        raise ValueError("radius must be non-negative")
    distance = DISTANCE(name_a, name_b)
    return distance is not None and distance <= radius


def CAN_SEE(name_a, name_b, board=None, radius=None):
    entity_a = _CTX.entities.get(name_a)
    entity_b = _CTX.entities.get(name_b)
    if (entity_a is None or not entity_a.alive or
            entity_b is None or not entity_b.alive):
        return False
    if radius is not None:
        if radius < 0:
            raise ValueError("radius must be non-negative")
        if not IN_RANGE(name_a, name_b, radius):
            return False
    if board is None:
        return True
    tile_board = _fc_nav_board(board)
    if tile_board is None:
        return False
    ax, ay = _CTX._to_px_center(entity_a)
    bx, by = _CTX._to_px_center(entity_b)
    tile_size = float(_CTX.tile)
    ax, ay, bx, by = ax / tile_size, ay / tile_size, bx / tile_size, by / tile_size
    start_cell = (int(math.floor(ax)), int(math.floor(ay)))
    goal_cell = (int(math.floor(bx)), int(math.floor(by)))
    blocked_set = set()
    for x, y in (start_cell, goal_cell):
        if (not tile_board.in_bounds(x, y) or
                _fc_sensor_blocked(tile_board, x, y, blocked_set)[0]):
            return False
    dx, dy = bx - ax, by - ay
    distance = math.sqrt(dx * dx + dy * dy)
    if distance == 0.0:
        return True
    hit = _fc_sensor_dda(tile_board, ax, ay, dx, dy, distance,
                         blocked_set, stop_cell=goal_cell)
    return hit is None


def NEARBY(name, tag, radius):
    if radius < 0:
        raise ValueError("radius must be non-negative")
    origin = _CTX.entities.get(name)
    if origin is None or not origin.alive or not _fc_entity_enabled(origin):
        return []
    ox, oy = _CTX._to_px_center(origin)
    radius_sq = radius * radius
    found = []
    for entity in _CTX.all_tag(tag):
        if (entity is origin or not entity.alive or
                not _fc_entity_enabled(entity)):
            continue
        ex, ey = _CTX._to_px_center(entity)
        dx, dy = ex - ox, ey - oy
        distance_sq = dx * dx + dy * dy
        if distance_sq <= radius_sq:
            found.append((distance_sq, entity.name, entity))
    found.sort(key=lambda item: (item[0], item[1]))
    return [item[2] for item in found]


def NEAREST(name, tag, radius=None):
    if radius is not None and radius < 0:
        raise ValueError("radius must be non-negative")
    origin = _CTX.entities.get(name)
    if origin is None or not origin.alive or not _fc_entity_enabled(origin):
        return None
    ox, oy = _CTX._to_px_center(origin)
    radius_sq = radius * radius if radius is not None else None
    best = None
    best_distance_sq = None
    for entity in _CTX.all_tag(tag):
        if (entity is origin or not entity.alive or
                not _fc_entity_enabled(entity)):
            continue
        ex, ey = _CTX._to_px_center(entity)
        dx, dy = ex - ox, ey - oy
        distance_sq = dx * dx + dy * dy
        if radius_sq is not None and distance_sq > radius_sq:
            continue
        if (best is None or distance_sq < best_distance_sq or
                (distance_sq == best_distance_sq and entity.name < best.name)):
            best, best_distance_sq = entity, distance_sq
    return best


def DIRECTION_TO(name_a, name_b):
    entity_a = _CTX.entities.get(name_a)
    entity_b = _CTX.entities.get(name_b)
    if (entity_a is None or not entity_a.alive or
            entity_b is None or not entity_b.alive):
        return None
    ax, ay = _CTX._to_px_center(entity_a)
    bx, by = _CTX._to_px_center(entity_b)
    dx, dy = bx - ax, by - ay
    distance = math.sqrt(dx * dx + dy * dy)
    if distance == 0:
        return (0.0, 0.0)
    return (dx / distance, dy / distance)


def _tile_direction(dx, dy):
    integer_types = (int,)
    try:
        integer_types = integer_types + (long,)
    except NameError:
        pass
    if (not isinstance(dx, integer_types) or
            not isinstance(dy, integer_types) or
            dx not in (-1, 0, 1) or dy not in (-1, 0, 1) or
            (dx == 0 and dy == 0)):
        raise ValueError("direction must be one adjacent tile")


def TILE_POSITION(name):
    e = _CTX.entities.get(name)
    if e is None or not e.alive:
        return None
    if e.space == "tile":
        return (int(e.x), int(e.y))
    if e.space == "px":
        return WORLD_TO_TILE(e.x, e.y)
    return None


def TILE_AHEAD(name, board, dx, dy, default=None):
    _tile_direction(dx, dy)
    position = TILE_POSITION(name)
    if position is None or _tilemap_get(board) is None:
        return default
    return TILE_GET(board, position[0] + dx, position[1] + dy, default)


def CAN_MOVE(name, board, dx, dy):
    _tile_direction(dx, dy)
    e = _CTX.entities.get(name)
    if e is None or not e.alive or _tilemap_get(board) is None:
        return False
    position = TILE_POSITION(name)
    if position is None:
        return False
    x, y = position
    tile_board = _tilemap_get(board)
    if not tile_board.in_bounds(x, y):
        return False
    if not TILE_WALKABLE(board, x + dx, y + dy):
        return False
    if dx != 0 and dy != 0:
        if (not TILE_WALKABLE(board, x + dx, y) or
                not TILE_WALKABLE(board, x, y + dy)):
            return False
    return True


def TILE_MOVE(name, board, dx, dy):
    _tile_direction(dx, dy)
    e = _CTX.entities.get(name)
    if (e is None or not e.alive or not _fc_entity_enabled(e) or
            e.space != "tile"):
        return False
    if int(e.x) != e.x or int(e.y) != e.y or e.grid_t > 0.0:
        return False
    if not CAN_MOVE(name, board, dx, dy):
        return False
    _CTX.grid_step(name, dx, dy)
    return True


def TILE_KIND(name, x, y):
    board = _tilemap_get(name)
    if board is None or not board.in_bounds(x, y):
        return None
    return _tile_definition(board, board.cells[y][x])["kind"]


def _fc_register_tile_handler(name, board, symbol, handler, event):
    if not isinstance(symbol, basestring) or len(symbol) != 1:
        raise ValueError("symbol must be a one-character string")
    if not callable(handler):
        raise ValueError("handler must be callable")
    registration = (name, board, symbol, handler, event)
    if registration not in _CTX.tile_handlers:
        _CTX.tile_handlers.append(registration)
    return handler


def ON_TILE(name, board, symbol, handler):
    return _fc_register_tile_handler(name, board, symbol, handler, "enter")


def ON_TILE_LEAVE(name, board, symbol, handler):
    return _fc_register_tile_handler(name, board, symbol, handler, "leave")


def _fc_tile_entity_valid(ctx, name, entity):
    return (ctx.entities.get(name) is entity and entity.alive and
            _fc_entity_enabled(entity))


def _fc_update_tile_contacts(ctx):
    if not ctx.tile_handlers:
        return

    scene = ctx.scene
    generation = ctx.scene_generation
    handlers = list(ctx.tile_handlers)
    registrations = {}
    for registration in handlers:
        name, board, symbol, handler, event = registration
        key = (name, board)
        registrations.setdefault(key, []).append(registration)

    for key in list(ctx.tile_contacts.keys()):
        if key[0] not in ctx.entities:
            del ctx.tile_contacts[key]

    for key, matching in registrations.items():
        name, board_name = key
        entity = ctx.entities.get(name)
        if entity is None or not entity.alive or not _fc_entity_enabled(entity):
            continue

        contact = ctx.tile_contacts.get(key)
        if contact is not None and contact["entity"] is not entity:
            del ctx.tile_contacts[key]
            contact = None

        position = TILE_POSITION(name)
        if position is None:
            if contact is not None:
                for reg in matching:
                    if reg[4] == "leave" and reg[2] == contact["symbol"]:
                        if not _fc_tile_entity_valid(ctx, name, entity):
                            break
                        reg[3](ctx, entity, contact["x"], contact["y"])
                        if ctx.scene_generation != generation or ctx.scene != scene:
                            return
                if ctx.tile_contacts.get(key) is contact:
                    del ctx.tile_contacts[key]
            continue

        tile = _safe_int(ctx.tile, 32)
        if tile <= 0:
            continue
        if entity.space == "px":
            x = int(math.floor((float(entity.x) + float(entity.w) / 2.0) / tile))
            y = int(math.floor((float(entity.y) + float(entity.h) / 2.0) / tile))
        else:
            x, y = position
        board_obj = _tilemap_get(board_name)
        if board_obj is None or not board_obj.in_bounds(x, y):
            if contact is not None:
                for reg in matching:
                    if reg[4] == "leave" and reg[2] == contact["symbol"]:
                        if not _fc_tile_entity_valid(ctx, name, entity):
                            break
                        reg[3](ctx, entity, contact["x"], contact["y"])
                        if ctx.scene_generation != generation or ctx.scene != scene:
                            return
                if ctx.tile_contacts.get(key) is contact:
                    del ctx.tile_contacts[key]
            continue

        symbol = TILE_GET(board_name, x, y)
        if contact is None:
            contact = {"entity": entity, "x": x, "y": y, "symbol": symbol}
            ctx.tile_contacts[key] = contact
            for reg in matching:
                if reg[4] == "enter" and reg[2] == symbol:
                    if not _fc_tile_entity_valid(ctx, name, entity):
                        break
                    reg[3](ctx, entity, x, y)
                    if ctx.scene_generation != generation or ctx.scene != scene:
                        return
            continue

        if contact["x"] != x or contact["y"] != y:
            old_contact = contact
            for reg in matching:
                if reg[4] == "leave" and reg[2] == old_contact["symbol"]:
                    if not _fc_tile_entity_valid(ctx, name, entity):
                        break
                    reg[3](ctx, entity, old_contact["x"], old_contact["y"])
                    if ctx.scene_generation != generation or ctx.scene != scene:
                        return
            if (not _fc_tile_entity_valid(ctx, name, entity) or
                    ctx.tile_contacts.get(key) is not old_contact):
                continue
            new_contact = {"entity": entity, "x": x, "y": y,
                           "symbol": symbol}
            ctx.tile_contacts[key] = new_contact
            for reg in matching:
                if reg[4] == "enter" and reg[2] == symbol:
                    if not _fc_tile_entity_valid(ctx, name, entity):
                        break
                    reg[3](ctx, entity, x, y)
                    if ctx.scene_generation != generation or ctx.scene != scene:
                        return


def COLLECT(board, x, y, replacement="."):
    kind = TILE_KIND(board, x, y)
    if kind not in ("coin", "key", "chest"):
        return False
    current = TILE_GET(board, x, y)
    if current is None or current == replacement:
        return False
    return TILE_SET(board, x, y, replacement)


def OPEN_DOOR(board, x, y):
    if TILE_GET(board, x, y) != "D":
        return False
    return TILE_SET(board, x, y, "d")


def CLOSE_DOOR(board, x, y):
    if TILE_GET(board, x, y) != "d":
        return False
    return TILE_SET(board, x, y, "D")


def TOGGLE_DOOR(board, x, y):
    symbol = TILE_GET(board, x, y)
    if symbol == "D":
        return TILE_SET(board, x, y, "d")
    if symbol == "d":
        return TILE_SET(board, x, y, "D")
    return False


def TILE_TO_WORLD(x, y):
    t = float(_CTX.tile)
    return (x * t + t / 2.0, y * t + t / 2.0)


def WORLD_TO_TILE(x, y):
    t = float(_CTX.tile)
    return (int(math.floor(float(x) / t)),
            int(math.floor(float(y) / t)))

def RESET(scene_name=None):
    FC_RESET(scene_name)


def BACKGROUND(name, seed=0, parallax=True):
    if name not in ("space", "mountains", "forest", "city", "desert", "ocean"):
        raise ValueError("unknown background: %s" % name)
    _CTX.background_spec = {"name": name, "seed": seed,
                            "parallax": bool(parallax)}
    _CTX.background_layers = None
    _CTX.background_size = None


def BACKGROUND_CLEAR():
    _CTX.background_spec = None
    _CTX.background_layers = None
    _CTX.background_size = None

def STOP():
    FC_STOP()


# Optional convenience: standalone runner (only if you want it for local dev)
def START_STANDALONE(scene_name=None):
    """
    For local testing outside CodeRoom. In CodeRoom you likely won't use this.
    """
    if pygame is None:
        raise Exception("pygame not available")
    try:
        pygame.init()
        screen = pygame.display.set_mode(_CTX.window)
        try:
            pygame.display.set_caption(_CTX.title)
        except Exception:
            pass
        clock = pygame.time.Clock()
        if scene_name is None:
            scene_name = _CTX.scene
        FC_BOOT(scene_name)
        running = True
        while running and _CTX.running:
            dt = clock.tick(_CTX.fps) / 1000.0
            events = pygame.event.get()
            FC_STEP(events, dt)
            FC_DRAW(screen)
            pygame.display.flip()
            for ev in events:
                if ev.type == pygame.QUIT:
                    running = False
    finally:
        FC_SHUTDOWN()
        try:
            _fc_native_audio_cleanup()
        finally:
            pygame.quit()

def START(scene_name=None):
    return START_STANDALONE(scene_name)

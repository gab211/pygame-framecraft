# frameCraftUI.py
# Compatible with CodeRoom pygame-light and standard pygame where supported.
# Text overlays + binding for frameCraft.
# Draw order: z (low->high). Supports screen-space and entity-space.

try:
    import pygame
except Exception:
    pygame = None

# ---------------- utils ----------------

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
    if c is None:
        return default
    if _is_list(c) and len(c) >= 3:
        return (_safe_int(c[0]), _safe_int(c[1]), _safe_int(c[2]))
    return default

def _clamp(v, a, b):
    if v < a: return a
    if v > b: return b
    return v

def _geometry_int(value, name, minimum=None):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError("%s must be an integer" % name)
    if minimum is not None and value < minimum:
        raise ValueError("%s is below its minimum" % name)
    return value

def _rect(rect):
    if not _is_list(rect) or len(rect) != 4:
        raise ValueError("rect must contain four integers")
    x, y, w, h = rect
    for value, name in ((x, "x"), (y, "y"), (w, "width"), (h, "height")):
        _geometry_int(value, name, 0 if name in ("width", "height") else None)
    return x, y, w, h

def _length(size, available):
    if isinstance(size, bool):
        raise ValueError("size must be pixels or a percentage")
    if isinstance(size, int):
        if size < 0:
            raise ValueError("size must not be negative")
        return min(size, available)
    if isinstance(size, str):
        if len(size) < 2 or size[-1] != "%":
            raise ValueError("invalid percentage")
        number = size[:-1]
        if not number or not number.isdigit():
            raise ValueError("invalid percentage")
        percent = int(number)
        if percent < 0 or percent > 100:
            raise ValueError("percentage must be between 0 and 100")
        return available * percent // 100
    raise ValueError("size must be an integer or percentage")

class Layout(object):
    def __init__(self, width, height, padding=0):
        self.width = _geometry_int(width, "width", 0)
        self.height = _geometry_int(height, "height", 0)
        padding = _geometry_int(padding, "padding", 0)
        px = min(padding, self.width // 2)
        py = min(padding, self.height // 2)
        self._remaining = (px, py, self.width - 2 * px, self.height - 2 * py)

    def remaining(self):
        return self._remaining

    def is_portrait(self):
        return self.height > self.width

    def _take(self, side, size):
        x, y, w, h = self._remaining
        horizontal = side in ("left", "right")
        available = w if horizontal else h
        amount = _length(size, available)
        if side == "top":
            result = (x, y, w, amount)
            self._remaining = (x, y + amount, w, h - amount)
        elif side == "bottom":
            result = (x, y + h - amount, w, amount)
            self._remaining = (x, y, w, h - amount)
        elif side == "left":
            result = (x, y, amount, h)
            self._remaining = (x + amount, y, w - amount, h)
        else:
            result = (x + w - amount, y, amount, h)
            self._remaining = (x, y, w - amount, h)
        return result

    def top(self, size): return self._take("top", size)
    def bottom(self, size): return self._take("bottom", size)
    def left(self, size): return self._take("left", size)
    def right(self, size): return self._take("right", size)

def _grid_cells(rect, count, gap, weights, horizontal):
    x, y, w, h = _rect(rect)
    count = _geometry_int(count, "count", 1)
    gap = _geometry_int(gap, "gap", 0)
    axis = w if horizontal else h
    gap = min(gap, axis // (count - 1)) if count > 1 else 0
    available = axis - gap * (count - 1)
    if weights is None:
        base, remainder = divmod(available, count)
        sizes = [base + (1 if i < remainder else 0) for i in range(count)]
    else:
        if not _is_list(weights) or len(weights) != count:
            raise ValueError("weights must match count")
        for weight in weights:
            _geometry_int(weight, "weight", 1)
        total = sum(weights)
        sizes = [available * weight // total for weight in weights]
        remainder = available - sum(sizes)
        for i in range(remainder):
            sizes[i] += 1
    cells = []
    offset = 0
    for size in sizes:
        if horizontal:
            cells.append((x + offset, y, size, h))
        else:
            cells.append((x, y + offset, w, size))
        offset += size + gap
    return cells

def Row(rect, count, gap=0, weights=None):
    return _grid_cells(rect, count, gap, weights, True)

def Column(rect, count, gap=0, weights=None):
    return _grid_cells(rect, count, gap, weights, False)

def Grid(rect, cols, rows, gap=0):
    cells = []
    for row in _grid_cells(rect, rows, gap, None, False):
        cells.extend(_grid_cells(row, cols, gap, None, True))
    return cells

def Inset(rect, padding):
    x, y, w, h = _rect(rect)
    padding = _geometry_int(padding, "padding", 0)
    px, py = min(padding, w // 2), min(padding, h // 2)
    return (x + px, y + py, w - 2 * px, h - 2 * py)

_ANCHORS = {
    "topleft": (0, 0), "top": (0.5, 0), "topright": (1, 0),
    "left": (0, 0.5), "center": (0.5, 0.5), "right": (1, 0.5),
    "bottomleft": (0, 1), "bottom": (0.5, 1), "bottomright": (1, 1)
}

def Anchor(rect, width, height, anchor="center"):
    x, y, w, h = _rect(rect)
    width = min(_geometry_int(width, "width", 0), w)
    height = min(_geometry_int(height, "height", 0), h)
    if anchor not in _ANCHORS:
        raise ValueError("unknown anchor")
    ax, ay = _ANCHORS[anchor]
    return (x + int((w - width) * ax + 0.5),
            y + int((h - height) * ay + 0.5), width, height)

def Wrap(rect, count, min_width, row_height, gap=0):
    x, y, w, h = _rect(rect)
    count = _geometry_int(count, "count", 0)
    min_width = _geometry_int(min_width, "min_width", 1)
    row_height = _geometry_int(row_height, "row_height", 1)
    gap = _geometry_int(gap, "gap", 0)
    if count == 0:
        return []
    cols = min(count, max(1, (w + gap) // (min_width + gap)))
    rows = (count + cols - 1) // cols
    if rows * row_height + (rows - 1) * gap > h:
        raise ValueError("insufficient height for wrapped cells")
    cell_w = (w - gap * (cols - 1)) // cols
    result = []
    for index in range(count):
        row, col = divmod(index, cols)
        result.append((x + col * (cell_w + gap), y + row * (row_height + gap), cell_w, row_height))
    return result

class Viewport(object):
    def __init__(self, rect, world):
        self.rect = _rect(rect)
        self.world = _rect(world)
        x, y, w, h = self.rect
        wx, wy, ww, wh = self.world
        if ww <= 0 or wh <= 0:
            raise ValueError("world dimensions must be positive")
        self.scale = min(float(w) / ww, float(h) / wh)
        cw, ch = ww * self.scale, wh * self.scale
        self.content = (x + (w - cw) / 2.0, y + (h - ch) / 2.0, cw, ch)

    def to_screen(self, x, y):
        wx, wy, ww, wh = self.world
        sx, sy, sw, sh = self.content
        return (sx + (x - wx) * self.scale, sy + (y - wy) * self.scale)

    def to_world(self, x, y):
        wx, wy, ww, wh = self.world
        sx, sy, sw, sh = self.content
        return (wx + (x - sx) / self.scale, wy + (y - sy) / self.scale)

    def contains(self, px, py):
        x, y, w, h = self.content
        return x <= px < x + w and y <= py < y + h

# ---------------- text object ----------------

class TextItem(object):
    __slots__ = (
        "name",
        "space",      # "screen" or "entity"
        "entity",     # entity name if space=="entity"
        "x", "y",     # position (screen px or local entity offset)
        "anchor",     # topleft, top, topright, left, center, right, bottomleft, bottom, bottomright
        "z",
        "text",       # static base text or template
        "bind",       # None or callable(ctx) or string key for ctx.vars
        "fmt",        # callable(value)->string OR format string with {v}
        "visible",
        # style
        "font",
        "size",
        "color",
        "bg",
        "border",
        "border_w",
        "pad",
        "alpha",
        "style",
        "states",
        "state_override",
        "transition_color",
        "transition_from",
        "transition_to",
        "transition_elapsed",
        "selected",
        "disabled",
        "hovered",
        "pressed"
    )
    def __init__(self, name):
        self.name = name
        self.space = "screen"
        self.entity = None
        self.x = 0
        self.y = 0
        self.anchor = "topleft"
        self.z = 0
        self.text = ""
        self.bind = None
        self.fmt = None
        self.visible = True
        self.font = None   # None = default
        self.size = 18
        self.color = (255,255,255)
        self.bg = None
        self.border = None
        self.border_w = 1
        self.pad = 4
        self.alpha = 255
        self.style = {}
        self.states = {}
        self.state_override = {}
        self.transition_color = None
        self.transition_from = None
        self.transition_to = None
        self.transition_elapsed = 0.0
        self.selected = False
        self.disabled = False
        self.hovered = False
        self.pressed = False

# ---------------- registry ----------------

_UI = {
    "items": {},     # name -> TextItem
    "order": []      # names in insertion order (used if z ties)
}

_UI_THEME = {}
_UI_THEMES = {
    "dark": {"color": (235, 242, 245), "bg": (37, 51, 65),
             "border": (72, 190, 210)},
    "light": {"color": (32, 43, 52), "bg": (232, 239, 242),
              "border": (36, 132, 153)}
}
_UI_EFFECT_CACHE = {}
_UI_EFFECT_CACHE_LIMIT = 48

def UI_THEME_PRESET(name):
    """Apply a built-in light/dark theme or a caller-registered named theme."""
    if name not in _UI_THEMES:
        raise ValueError("unknown UI theme: %s" % name)
    return UI_THEME(_UI_THEMES[name])

def UI_THEME_REGISTER(name, style):
    """Register a named theme, copying its style dictionary."""
    if not isinstance(name, str) or not name:
        raise ValueError("theme name must be a non-empty string")
    if not isinstance(style, dict):
        raise ValueError("theme style must be a dictionary")
    _UI_THEMES[name] = dict(style)
    return dict(_UI_THEMES[name])

def UI_THEME(style=None):
    """Set or retrieve the default text style without retaining caller dictionaries."""
    global _UI_THEME
    if style is None:
        return dict(_UI_THEME)
    if not isinstance(style, dict):
        raise ValueError("theme style must be a dictionary")
    _UI_THEME = dict(style)
    return dict(_UI_THEME)

def _text_style(it):
    # Merge into a fresh dictionary so neither theme nor widget input is mutated.
    style = {"font": it.font, "size": it.size, "color": it.color,
             "bg": it.bg, "border": it.border, "border_w": it.border_w,
             "pad": it.pad, "alpha": it.alpha}
    style.update(_UI_THEME)
    style.update(it.style)
    state_style = it.states.get(_text_state(it), {})
    style.update(dict(state_style))
    style.update(it.state_override)
    return style

def _transition_color(it, target, dt, duration):
    """Advance an opt-in RGB transition using elapsed seconds from the caller."""
    duration = _safe_float(duration, 0.0)
    if duration <= 0.0:
        it.transition_color = None
        it.transition_from = None
        it.transition_to = None
        it.transition_elapsed = 0.0
        return _col(target)

    target_color = _col(target)
    current = it.transition_color
    if current is None:
        current = _col(it.color)
    if it.transition_to != target_color:
        it.transition_from = current
        it.transition_to = target_color
        it.transition_elapsed = 0.0
    it.transition_elapsed = min(duration, it.transition_elapsed + max(0.0, _safe_float(dt, 0.0)))
    ratio = it.transition_elapsed / duration
    color = tuple(int(it.transition_from[channel] +
                      (it.transition_to[channel] - it.transition_from[channel]) * ratio + 0.5)
                  for channel in range(3))
    it.transition_color = color
    if ratio >= 1.0:
        it.transition_from = target_color
    return color

def _effect_signature(width, height, style):
    keys = ("bg", "bg_alpha", "radius", "shadow", "bevel", "inset", "gradient_h",
            "gradient_v", "glow")
    values = []
    for key in keys:
        value = style.get(key)
        if isinstance(value, list):
            value = tuple(value)
        values.append((key, value))
    return (width, height, tuple(values))

def _alpha_color(value, alpha):
    color = _col(value)
    alpha = _clamp(_safe_int(alpha, 255), 0, 255)
    if _is_list(value) and len(value) >= 4:
        alpha = _clamp(_safe_int(value[3], alpha), 0, 255)
    return color + (alpha,)

def _surface_alpha_supported(surface):
    """Return whether the surface renderer accepts per-pixel alpha fills."""
    try:
        return bool(surface.get_flags() & pygame.SRCALPHA)
    except Exception:
        return False

def _effect_enabled(style):
    for key in ("radius", "shadow", "bevel", "inset", "gradient_h",
                "gradient_v", "glow"):
        value = style.get(key)
        if value is not None and value is not False and value != 0:
            return True
    return False

def _effect_surface(width, height, style):
    """Return a bounded cached surface for optional text-box effects."""
    signature = _effect_signature(width, height, style)
    cached = _UI_EFFECT_CACHE.get(signature)
    if cached is not None:
        return cached
    if pygame is None:
        return None
    try:
        margin = 4 if style.get("shadow") or style.get("glow") else 0
        try:
            surface = pygame.Surface((width + margin * 2, height + margin * 2),
                                     pygame.SRCALPHA)
            surface.fill((0, 0, 0, 0))
            supports_alpha = _surface_alpha_supported(surface)
        except Exception:
            surface = pygame.Surface((width + margin * 2, height + margin * 2))
            supports_alpha = _surface_alpha_supported(surface)
            if not supports_alpha:
                surface.fill((0, 0, 0))
        style = dict(style)
        style["_supports_alpha"] = supports_alpha
        _draw_box_effects(surface, width, height, style, margin)
    except Exception:
        return None
    if len(_UI_EFFECT_CACHE) >= _UI_EFFECT_CACHE_LIMIT:
        _UI_EFFECT_CACHE.clear()
    _UI_EFFECT_CACHE[signature] = surface
    return surface

def _effect_color(value, fallback):
    if _is_list(value) and len(value) >= 3:
        return _col(value, fallback)
    return fallback

def _draw_box_effects(surface, width, height, style, margin=0):
    """Draw simple, bounded box effects using baseline pygame draw primitives."""
    draw = pygame.draw
    radius = min(max(0, _safe_int(style.get("radius", 0), 0)),
                 width // 2, height // 2, 64)
    box = pygame.Rect(margin, margin, width, height)
    bg = style.get("bg")
    if bg is not None:
        if style.get("_supports_alpha", False):
            draw.rect(surface, _alpha_color(bg, style.get("bg_alpha", 255)), box, 0)
        else:
            draw.rect(surface, _col(bg), box, 0)
    # Gradient work is bounded to 32 strips per axis.
    for key in ("gradient_h", "gradient_v"):
        gradient = style.get(key)
        if not _is_list(gradient) or len(gradient) < 2:
            continue
        first, last = _col(gradient[0]), _col(gradient[1])
        steps = min(32, width if key == "gradient_h" else height)
        if steps <= 0:
            continue
        for index in range(steps):
            ratio = float(index) / max(1, steps - 1)
            color = tuple(int(first[channel] + (last[channel] - first[channel]) * ratio)
                          for channel in range(3))
            if key == "gradient_h":
                x0 = index * width // steps
                x1 = (index + 1) * width // steps
                rect = pygame.Rect(margin + x0, margin, max(1, x1 - x0), height)
            else:
                y0 = index * height // steps
                y1 = (index + 1) * height // steps
                rect = pygame.Rect(margin, margin + y0, width, max(1, y1 - y0))
            draw.rect(surface, color, rect, 0)
    shadow = style.get("shadow")
    if shadow:
        color = _effect_color(shadow, (0, 0, 0))
        shadow_rect = pygame.Rect(margin + 2, margin + 2, width, height)
        draw.rect(surface, color, shadow_rect, 0)
    bevel = style.get("bevel")
    if bevel:
        light = (255, 255, 255) if bevel is True else _effect_color(bevel, (255, 255, 255))
        dark = (0, 0, 0)
        draw.line(surface, light, (margin, margin), (margin + width - 1, margin), 1)
        draw.line(surface, light, (margin, margin), (margin, margin + height - 1), 1)
        draw.line(surface, dark, (margin, margin + height - 1),
                  (margin + width - 1, margin + height - 1), 1)
        draw.line(surface, dark, (margin + width - 1, margin),
                  (margin + width - 1, margin + height - 1), 1)
    inset = style.get("inset")
    if inset:
        color = _effect_color(inset, (0, 0, 0))
        draw.rect(surface, color, pygame.Rect(margin + 1, margin + 1,
                                               max(0, width - 2), max(0, height - 2)), 1)
    glow = style.get("glow")
    if glow:
        color = _effect_color(glow, (120, 200, 255))
        # A small fixed number of outlines bounds draw work independently of input.
        for border in range(1, 4):
            rect = pygame.Rect(max(0, margin - border), max(0, margin - border),
                               width + border * 2, height + border * 2)
            draw.rect(surface, color, rect, 1)
    if radius:
        try:
            draw.rect(surface, _col(style.get("bg"), (0, 0, 0)), box,
                      max(1, radius // 4), border_radius=radius)
        except Exception:
            pass

def _text_state(it, hovered=False, pressed=False):
    """Resolve an explicitly supplied state; disabled and pressed take priority."""
    if it.disabled:
        return "disabled"
    if pressed or it.pressed:
        return "pressed"
    if hovered or it.hovered:
        return "hover"
    if it.selected:
        return "selected"
    return "normal"

def UI_RESET():
    # call from scene build to clear UI, or from frameCraft reset hook
    _UI["items"] = {}
    _UI["order"] = []

def UI_TEXT(name, x, y, text="", anchor="topleft", z=0, space="screen", entity=None,
            bind=None, fmt=None,
            font=None, size=18, color=(255,255,255),
            bg=None, border=None, border_w=1, pad=4, alpha=255, visible=True,
            style=None, state=None, states=None, selected=False, disabled=False,
            hovered=False, pressed=False):
    """
    Create or update a text item.
    bind:
      - None: uses text as-is
      - string: key in ctx.vars
      - callable(ctx)->value
      - tuple ("var", "punkte") or ("entity", "player", "x") (optional convenience)
    fmt:
      - None: value -> str(value)
      - string with "{v}" placeholder
      - callable(value)->string
    """
    it = _UI["items"].get(name)
    if it is None:
        it = TextItem(name)
        _UI["items"][name] = it
        _UI["order"].append(name)

    it.x = x; it.y = y
    it.text = text
    it.anchor = anchor
    it.z = z
    it.space = space
    it.entity = entity
    it.bind = bind
    it.fmt = fmt
    it.font = font
    it.size = size
    it.color = color
    it.bg = bg
    it.border = border
    it.border_w = border_w
    it.pad = pad
    it.alpha = _clamp(_safe_int(alpha, 255), 0, 255)
    if style is not None and not isinstance(style, dict):
        raise ValueError("style must be a dictionary")
    if state is not None and not isinstance(state, dict):
        raise ValueError("state must be a dictionary")
    if states is not None and not isinstance(states, dict):
        raise ValueError("states must be a dictionary")
    it.style = dict(style or {})
    it.states = {}
    for state_name, state_style in (states or {}).items():
        if not isinstance(state_style, dict):
            raise ValueError("each state style must be a dictionary")
        it.states[state_name] = dict(state_style)
    if state:
        if not isinstance(state, dict):
            raise ValueError("state must be a dictionary")
        it.state_override = dict(state or {})
    else:
        it.state_override = {}
    for state_name in it.states:
        if state_name not in ("normal", "hover", "pressed", "selected", "disabled"):
            raise ValueError("unknown text state: %s" % state_name)
        if not isinstance(it.states[state_name], dict):
            raise ValueError("each state style must be a dictionary")
    it.selected = bool(selected)
    it.disabled = bool(disabled)
    it.hovered = bool(hovered)
    it.pressed = bool(pressed)
    it.visible = bool(visible)
    return it

def UI_HIDE(name, visible=False):
    it = _UI["items"].get(name)
    if it is not None:
        it.visible = bool(visible)

def _dashboard_rect(rect):
    return _rect(rect)

def _dashboard_gfx():
    import frameCraftGFX
    return frameCraftGFX

def Panel(name, rect, entity, title=None, style=None, z=0):
    """Compose a GFX panel background and optional UI_TEXT title."""
    x, y, width, height = _dashboard_rect(rect)
    style = dict(style or {})
    gfx = _dashboard_gfx()
    parts = [gfx.P_RECT(x, y, width, height,
                               fill=style.get("bg", (37, 51, 65)),
                               outline=style.get("border"),
                               width=style.get("border_w", 1),
                               z=z, anchor="topleft") ]
    entity.data["gfx_screen_space"] = True
    gfx.set_gfx(entity, parts)
    if title is not None:
        UI_TEXT(name + "_title", x + style.get("pad", 8), y + style.get("pad", 8),
                title, size=style.get("size", 18),
                color=style.get("color", (235, 242, 245)), z=z)
    return parts

def Metric(name, rect, label, bind, style=None, fmt=None, z=0):
    """Register a compact label/value metric using the existing UI binding."""
    x, y, width, height = _dashboard_rect(rect)
    if width == 0 or height == 0:
        raise ValueError("metric rectangle must have positive dimensions")
    style = dict(style or {})
    UI_TEXT(name, x, y, label, size=style.get("label_size", 14),
            color=style.get("label_color", (150, 170, 182)), z=z)
    return UI_TEXT(name + "_value", x, y + style.get("value_offset", height // 2),
                   bind=bind, fmt=fmt, size=style.get("size", 18),
                   color=style.get("color", (235, 242, 245)), z=z)

def Status(name, rect, bind, style=None, fmt=None, z=0):
    """Register a bound status string; no hit target is created."""
    x, y, width, height = _dashboard_rect(rect)
    if width == 0 or height == 0:
        raise ValueError("status rectangle must have positive dimensions")
    style = dict(style or {})
    return UI_TEXT(name, x, y, bind=bind, fmt=fmt,
                   size=style.get("size", 16), color=style.get("color", (235, 242, 245)),
                   bg=style.get("bg"), border=style.get("border"),
                   border_w=style.get("border_w", 1), pad=style.get("pad", 4), z=z)

def Legend(name, rect, entity, entries, style=None, z=0):
    """Register static legend labels and color swatches as GFX parts."""
    x, y, width, height = _dashboard_rect(rect)
    if width == 0 or height == 0:
        raise ValueError("legend rectangle must have positive dimensions")
    style = dict(style or {})
    if not isinstance(entries, (list, tuple)):
        raise ValueError("entries must be a sequence")
    row_height = max(1, height // max(1, len(entries)))
    gfx = _dashboard_gfx()
    parts = []
    for index, entry in enumerate(entries):
        if not isinstance(entry, (list, tuple)) or len(entry) != 2:
            raise ValueError("legend entries must be (label, color) pairs")
        label, color = entry
        row_y = y + index * row_height
        parts.append(gfx.P_RECT(x, row_y + 3, 10, 10,
                     fill=color, z=z, anchor="topleft"))
        UI_TEXT("%s_%d" % (name, index), x + 16, row_y, label,
                size=style.get("size", 14), color=style.get("color", (235, 242, 245)), z=z)
    entity.data["gfx_screen_space"] = True
    gfx.set_gfx(entity, parts)
    return parts

class BarAxis(object):
    """Shared numeric scale for comparable dashboard bars."""
    def __init__(self, minimum, maximum, unit=""):
        try:
            minimum = float(minimum)
            maximum = float(maximum)
        except Exception:
            raise ValueError("axis bounds must be numeric")
        if minimum > maximum:
            raise ValueError("axis minimum must not exceed maximum")
        self.minimum = min(minimum, 0.0)
        self.maximum = max(maximum, 0.0)
        if self.minimum == self.maximum:
            self.minimum, self.maximum = -1.0, 1.0
        self.unit = unit

    def position(self, value, rect):
        """Return the clamped x coordinate for a value in a horizontal bar rect."""
        x, y, width, height = _dashboard_rect(rect)
        try:
            value = float(value)
        except Exception:
            raise ValueError("axis value must be numeric")
        ratio = (value - self.minimum) / (self.maximum - self.minimum)
        return x + int(width * _clamp(ratio, 0.0, 1.0) + 0.5)

    def zero(self, rect):
        return self.position(0.0, rect)


def ProgressBar(name, rect, entity, value, axis, style=None, z=0):
    """Draw a signed horizontal value bar using a reusable BarAxis scale."""
    x, y, width, height = _dashboard_rect(rect)
    if width <= 0 or height <= 0:
        raise ValueError("progress bar rectangle must have positive dimensions")
    if not isinstance(axis, BarAxis):
        raise ValueError("axis must be a BarAxis")
    style = dict(style or {})
    value = float(value)
    zero_x = axis.zero(rect)
    value_x = axis.position(value, rect)
    left = min(zero_x, value_x)
    bar_width = abs(value_x - zero_x)
    gfx = _dashboard_gfx()
    parts = [gfx.P_RECT(x, y, width, height,
                        fill=style.get("bg", (55, 65, 75)),
                        outline=style.get("border"),
                        width=style.get("border_w", 1), z=z, anchor="topleft")]
    entity.data["gfx_screen_space"] = True
    if bar_width:
        parts.append(gfx.P_RECT(left, y, bar_width, height,
                                fill=style.get("color", (36, 166, 120)),
                                z=z + 1, anchor="topleft"))
    gfx.set_gfx(entity, parts)
    return parts

# ---------------- binding resolution ----------------

def _resolve_bind(ctx, bind):
    if bind is None:
        return None, False

    # bind = callable(ctx)
    try:
        if callable(bind):
            return bind(ctx), True
    except Exception:
        pass

    # bind = "punkte" -> ctx.vars["punkte"]
    if isinstance(bind, str) or (hasattr(__builtins__, "basestring") and isinstance(bind, basestring)):
        try:
            return ctx.vars.get(bind), True
        except Exception:
            return None, True

    # bind = ("var", "punkte") OR ("entity","player","x")
    if _is_list(bind) and len(bind) >= 2:
        kind = bind[0]
        if kind == "var":
            try:
                return ctx.vars.get(bind[1]), True
            except Exception:
                return None, True
        if kind == "entity" and len(bind) >= 3:
            try:
                e = ctx.E(bind[1])
                if e is None: return None, True
                return getattr(e, bind[2], None), True
            except Exception:
                return None, True

    return None, False

def _apply_fmt(value, fmt):
    if fmt is None:
        return str(value)
    # fmt = callable(value)
    try:
        if callable(fmt):
            return str(fmt(value))
    except Exception:
        pass
    # fmt = "Score: {v}"
    try:
        if isinstance(fmt, str) or (hasattr(__builtins__, "basestring") and isinstance(fmt, basestring)):
            return fmt.replace("{v}", str(value))
    except Exception:
        pass
    return str(value)

# ---------------- anchor helpers ----------------

def _anchor_pos(anchor, x, y, w, h):
    # returns top-left position for drawing
    if anchor == "topleft":
        return x, y
    if anchor == "top":
        return x - w//2, y
    if anchor == "topright":
        return x - w, y
    if anchor == "left":
        return x, y - h//2
    if anchor == "center":
        return x - w//2, y - h//2
    if anchor == "right":
        return x - w, y - h//2
    if anchor == "bottomleft":
        return x, y - h
    if anchor == "bottom":
        return x - w//2, y - h
    if anchor == "bottomright":
        return x - w, y - h
    return x, y

# ---------------- entity position helpers ----------------

def _entity_center_px(ctx, e):
    ex = _safe_float(getattr(e, "x", 0.0), 0.0)
    ey = _safe_float(getattr(e, "y", 0.0), 0.0)
    if getattr(e, "space", "px") == "tile":
        t = _safe_float(getattr(ctx, "tile", 32.0), 32.0)
        return (ex * t + t/2.0, ey * t + t/2.0)
    return (ex, ey)

# ---------------- draw ----------------

def UI_DRAW(screen, ctx, dt=None):
    if pygame is None:
        return
    try:
        items = _UI["items"]
        if not items:
            return
    except Exception:
        return

    # sort by z, stable by insertion order
    order = _UI["order"]
    def _k(name):
        it = items.get(name)
        return (_safe_int(getattr(it, "z", 0), 0), order.index(name) if name in order else 999999)

    names = list(order)
    try:
        names.sort(key=_k)
    except Exception:
        pass

    for name in names:
        it = items.get(name)
        if it is None or not it.visible:
            continue

        style = _text_style(it)
        transition_duration = _safe_float(style.get("transition_duration", 0.0), 0.0)
        if transition_duration > 0.0:
            if dt is None:
                item_dt = getattr(ctx, "dt", 0.0)
            else:
                item_dt = dt
            style["color"] = _transition_color(it, style.get("color"), item_dt,
                                               transition_duration)

        # build text
        s = it.text
        val, has = _resolve_bind(ctx, it.bind)
        if has:
            s = _apply_fmt(val, it.fmt)

        if s is None:
            continue
        s = str(s)

        # skip empty text (do not draw anything, no bg/border either)
        try:
            if len(s.strip()) == 0:
                continue
        except Exception:
            if len(s) == 0:
                continue

        # load font
        try:
            font = pygame.font.Font(style.get("font"), _safe_int(style.get("size", 18), 18))
        except Exception:
            try:
                font = pygame.font.Font(None, _safe_int(style.get("size", 18), 18))
            except Exception:
                continue

        # render text surface
        try:
            surf = font.render(s, 1, _col(style.get("color")))
        except Exception:
            continue

        # apply alpha if supported
        try:
            if style.get("alpha", 255) < 255:
                surf.set_alpha(_safe_int(style.get("alpha", 255), 255))
        except Exception:
            pass

        tw, th = surf.get_size()
        pad = _safe_int(style.get("pad", 4), 4)
        box_w = tw + pad*2
        box_h = th + pad*2

        # compute base position
        x = _safe_int(it.x, 0)
        y = _safe_int(it.y, 0)

        if it.space == "entity":
            try:
                e = ctx.E(it.entity)
            except Exception:
                e = None
            if (e is None or not getattr(e, "alive", True) or
                    not e.data.get("_fc_visible", True)):
                continue
            cx, cy = _entity_center_px(ctx, e)
            try:
                cx, cy = ctx._world_to_screen(cx, cy)
            except Exception:
                pass
            x += _safe_int(cx, 0)
            y += _safe_int(cy, 0)

        # anchor box top-left
        bx, by = _anchor_pos(it.anchor, x, y, box_w, box_h)

        # background + border
        if style.get("bg") is not None or _effect_enabled(style):
            try:
                r = pygame.Rect(_safe_int(bx), _safe_int(by), box_w, box_h)
                bg_value = style.get("bg")
                transparent_bg = (bg_value is not None and
                                  (style.get("bg_alpha", 255) < 255 or
                                   (_is_list(bg_value) and len(bg_value) >= 4 and
                                    _safe_int(bg_value[3], 255) < 255)))
                effect_style = dict(style)
                if transparent_bg:
                    # Draw the alpha background onto the destination separately;
                    # otherwise an opaque effect surface would cover it.
                    effect_style["bg"] = None
                effect_surface = _effect_surface(box_w, box_h, effect_style)
                if effect_surface is not None:
                    margin = 4 if style.get("shadow") or style.get("glow") else 0
                    screen.blit(effect_surface, (_safe_int(bx) - margin,
                                                 _safe_int(by) - margin))
                    if transparent_bg:
                        if _surface_alpha_supported(effect_surface):
                            pygame.draw.rect(screen,
                                             _alpha_color(bg_value,
                                                          style.get("bg_alpha", 255)),
                                             r, 0)
                        else:
                            pygame.draw.rect(screen, _col(bg_value), r, 0)
                elif style.get("bg") is not None:
                    pygame.draw.rect(screen, _col(style.get("bg")), r, 0)
                if style.get("border") is not None:
                    pygame.draw.rect(screen, _col(style.get("border")), r,
                                     _safe_int(style.get("border_w", 1), 1))
            except Exception:
                pass

        # blit text inside box
        try:
            screen.blit(surf, (_safe_int(bx + pad), _safe_int(by + pad)))
        except Exception:
            pass
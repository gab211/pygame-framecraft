"""Classic text-slide presentations built on the frameCraft runtime."""
import json
import math
import frameCraft as fc
import frameCraftUI as ui
import frameCraftGFX as gfx

try:
    import pygame
except Exception:
    pygame = None


class Slide(object):
    def __init__(self, id, layout, title="", subtitle="", text="",
                 bullets=None, image=None, chart=None, simulation=None,
                 right_text="", right_bullets=None, table=None,
                 text_above="", text_below=""):
        self.id = id
        self.layout = layout
        self.title = title
        self.subtitle = subtitle
        self.text = text
        self.bullets = bullets
        self.image = image
        self.chart = chart
        self.table = table
        self.simulation = simulation
        self.right_text = right_text
        self.right_bullets = right_bullets
        self.text_above = text_above
        self.text_below = text_below


class PresentationTheme(object):
    def __init__(self, preset="dark", background=None, foreground=None,
                 accent=None, font=None, title_size=56, body_size=30,
                 margin=48):
        if preset not in ("dark", "light"):
            raise ValueError("preset must be 'dark' or 'light'")
        self.preset = preset
        defaults = ((24, 31, 42), (242, 245, 248), (80, 190, 220))
        if preset == "light":
            defaults = ((246, 247, 249), (32, 38, 46), (30, 120, 170))
        self.background = background if background is not None else defaults[0]
        self.foreground = foreground if foreground is not None else defaults[1]
        self.accent = accent if accent is not None else defaults[2]
        self.font = font
        self.title_size = _positive_int(title_size, "title_size")
        self.body_size = _positive_int(body_size, "body_size")
        self.margin = _positive_int(margin, "margin", allow_zero=True)
        for name in ("background", "foreground", "accent"):
            setattr(self, name, _color(getattr(self, name), name))


def _positive_int(value, name, allow_zero=False):
    if isinstance(value, bool) or not isinstance(value, int) or value < (0 if allow_zero else 1):
        raise ValueError("%s must be a %s integer" % (name, "nonnegative" if allow_zero else "positive"))
    return value


def _color(value, name):
    if not isinstance(value, (tuple, list)) or len(value) != 3:
        raise ValueError("%s must be an RGB triple" % name)
    if any(isinstance(c, bool) or not isinstance(c, int) or c < 0 or c > 255 for c in value):
        raise ValueError("%s channels must be integers from 0 to 255" % name)
    return tuple(value)


def _json_object(value, name, allowed):
    if not isinstance(value, dict):
        raise ValueError("%s must be an object" % name)
    known = {}
    for key in value:
        if value[key] is None:
            continue
        if key in allowed:
            known[key] = value[key]
        else:
            print("Presentation warning: %s.%s is not supported and is ignored" % (name, key))
    return known


def _check_slide(slide):
    if slide.layout not in ("title", "content", "two_columns", "simulation", "table", "chart"):
        raise ValueError("slide %s: unsupported layout %r" % (slide.id, slide.layout))
    for name in ("title", "subtitle", "text", "right_text", "text_above", "text_below"):
        if not isinstance(getattr(slide, name), str):
            raise ValueError("slide %s: %s must be a string" % (slide.id, name))
    for field in ("bullets", "right_bullets"):
        value = getattr(slide, field)
        if value is not None and (not isinstance(value, (list, tuple)) or
                                  any(not isinstance(item, str) for item in value)):
            raise ValueError("slide %s: %s must be a sequence of strings" % (slide.id, field))
    if slide.text and slide.bullets:
        raise ValueError("slide %s: use text or bullets, not both" % slide.id)
    if slide.right_text and slide.right_bullets:
        raise ValueError("slide %s: use right_text or right_bullets, not both" % slide.id)
    if slide.layout != "title" and slide.subtitle:
        raise ValueError("slide %s: subtitle is only supported by title layout" % slide.id)
    if slide.layout == "title" and (slide.text or slide.bullets):
        raise ValueError("slide %s: text and bullets require a content layout" % slide.id)
    if slide.layout != "two_columns" and (slide.right_text or slide.right_bullets):
        raise ValueError("slide %s: right_text and right_bullets require two_columns" % slide.id)
    if slide.image is not None:
        raise ValueError("slide %s: image is not implemented" % slide.id)
    if slide.layout not in ("table", "chart") and (slide.text_above or slide.text_below):
        raise ValueError("slide %s: information texts require table or chart layout" % slide.id)
    if slide.layout in ("table", "chart"):
        if slide.text or slide.bullets:
            raise ValueError("slide %s: text and bullets require a content layout" % slide.id)
        data = slide.table if slide.layout == "table" else slide.chart
        if not isinstance(data, dict):
            raise ValueError("slide %s: %s must be an object" % (slide.id, slide.layout))
        if slide.layout == "table":
            headers, rows = data.get("headers"), data.get("rows")
            if not isinstance(headers, (list, tuple)) or not headers or any(not isinstance(x, str) or "\n" in x for x in headers):
                raise ValueError("table headers must be a non-empty sequence of single-line strings")
            if not isinstance(rows, (list, tuple)) or any(not isinstance(row, (list, tuple)) or len(row) != len(headers) for row in rows):
                raise ValueError("table rows must match the headers")
            for row in rows:
                for value in row:
                    if isinstance(value, bool) or not isinstance(value, (str, int, float)) or "\n" in str(value):
                        raise ValueError("table cells must be single-line strings or numbers")
        else:
            categories, values = data.get("categories"), data.get("values")
            if not isinstance(categories, (list, tuple)) or not categories or any(not isinstance(x, str) or "\n" in x for x in categories):
                raise ValueError("chart categories must be a non-empty sequence of single-line strings")
            if not isinstance(values, (list, tuple)) or len(values) != len(categories) or any(isinstance(x, bool) or not isinstance(x, (int, float)) or x != x or abs(x) == float("inf") for x in values):
                raise ValueError("chart values must be finite numbers matching categories")
            for name in ("x_label", "y_label"):
                if not isinstance(data.get(name, ""), str) or "\n" in data.get(name, ""):
                    raise ValueError("chart axis labels must be single-line strings")
    if slide.layout != "table" and slide.table is not None:
        raise ValueError("slide %s: table requires table layout" % slide.id)
    if slide.layout != "chart" and slide.chart is not None:
        raise ValueError("slide %s: chart requires chart layout" % slide.id)
    if slide.layout == "simulation":
        if not callable(slide.simulation):
            raise ValueError("slide %s: simulation must be a callable factory" % slide.id)
        if slide.text or slide.bullets:
            raise ValueError("slide %s: text and bullets require a content layout" % slide.id)
    elif slide.simulation is not None:
        raise ValueError("slide %s: simulation requires simulation layout" % slide.id)


def _slide_from_json(raw, index, simulations, seen):
    label = "slides[%s]" % index
    if not isinstance(raw, dict):
        raise ValueError("%s must be an object" % label)
    slide_id = raw.get("id")
    if not isinstance(slide_id, str) or not slide_id.strip():
        raise ValueError("%s.id must be a non-empty string" % label)
    label = "slide %s" % slide_id
    if slide_id in seen:
        raise ValueError("duplicate slide id: %s" % slide_id)
    layouts = {"title": {"subtitle"}, "content": {"text", "bullets"},
               "two_columns": {"text", "bullets", "right_text", "right_bullets"},
               "simulation": {"simulation"}, "table": {"table", "text_above", "text_below"},
               "chart": {"chart", "text_above", "text_below"}}
    layout = raw.get("layout")
    if not isinstance(layout, str) or layout not in layouts:
        raise ValueError("%s.layout is unsupported: %r" % (label, layout))
    fields = _json_object(raw, label, {"id", "layout", "title"} | layouts[layout])
    for name in ("title", "subtitle", "text", "right_text", "text_above", "text_below"):
        if name in fields and not isinstance(fields[name], str):
            raise ValueError("%s.%s must be a string" % (label, name))
    for name in ("bullets", "right_bullets"):
        if name in fields and (not isinstance(fields[name], list) or
                               any(not isinstance(item, str) for item in fields[name])):
            raise ValueError("%s.%s must be an array of strings" % (label, name))
    for text_field, bullets_field in (("text", "bullets"), ("right_text", "right_bullets")):
        if fields.get(text_field) and fields.get(bullets_field):
            print("Presentation warning: %s: %s is ignored because %s is set"
                  % (label, text_field, bullets_field))
            fields[text_field] = ""
    if layout == "simulation":
        name = fields.get("simulation")
        if not isinstance(name, str) or not name.strip():
            raise ValueError("%s.simulation must be a non-empty string" % label)
        if name not in simulations:
            raise ValueError("%s.simulation: unknown simulation %r" % (label, name))
        if not callable(simulations[name]):
            raise ValueError("%s.simulation: %r must map to a callable factory" % (label, name))
        fields["simulation"] = simulations[name]
    slide = Slide(**fields)
    _check_slide(slide)
    return slide


def _hint_slide(raw, index, error, seen):
    slide_id = raw.get("id") if isinstance(raw, dict) else None
    if not isinstance(slide_id, str) or not slide_id.strip() or slide_id in seen:
        slide_id = "invalid-%d" % index
    return Slide(slide_id, "content", "Slide not available",
                 text="This slide could not be shown: %s" % error)


_active_presentation = None


class SimulationAdapter(object):
    def enter(self, context):
        pass

    def pause(self):
        pass

    def resume(self):
        pass

    def reset(self):
        pass

    def leave(self):
        pass


class Presentation(object):
    @classmethod
    def from_json(cls, path, simulations=None):
        """Load a declarative presentation without importing code; invalid slides become hint slides."""
        with open(path, "r") as source:
            text = source.read()
        try:
            data = json.loads(text)
        except ValueError as error:
            raise ValueError("presentation JSON is invalid: %s" % error)
        _json_object(data, "presentation", {"schemaVersion", "title", "size", "theme", "slides"})
        if data.get("schemaVersion") != "1.0":
            raise ValueError("schemaVersion must be '1.0'")
        if simulations is None:
            simulations = {}
        if not isinstance(simulations, dict):
            raise ValueError("simulations must be a dictionary")
        if "title" in data and not isinstance(data["title"], str):
            raise ValueError("title must be a string")
        size = data.get("size", [1280, 720])
        if not isinstance(size, list) or len(size) != 2:
            raise ValueError("size must be an array of two positive integers")
        for value in size:
            _positive_int(value, "size")
        theme_data = _json_object(data.get("theme", {}), "theme", {"preset", "background", "foreground", "accent",
                                                                   "font", "title_size", "body_size", "margin"})
        if theme_data.get("font") == "":
            del theme_data["font"]
        if "preset" in theme_data and theme_data["preset"] not in ("dark", "light"):
            raise ValueError("theme.preset must be 'dark' or 'light'")
        if "font" in theme_data and not isinstance(theme_data["font"], str):
            raise ValueError("theme.font must be a string")
        for name in ("background", "foreground", "accent"):
            if name in theme_data:
                if not isinstance(theme_data[name], list):
                    raise ValueError("theme.%s must be an RGB array" % name)
                _color(theme_data[name], "theme." + name)
        for name in ("title_size", "body_size", "margin"):
            if name in theme_data:
                _positive_int(theme_data[name], "theme." + name, allow_zero=(name == "margin"))
        raw_slides = data.get("slides")
        if not isinstance(raw_slides, list) or not raw_slides:
            raise ValueError("slides must be a non-empty array")
        slides = []
        seen = set()
        for index, raw in enumerate(raw_slides):
            try:
                slide = _slide_from_json(raw, index, simulations, seen)
            except (ValueError, TypeError) as error:
                print("Presentation warning: slides[%s] replaced by a hint slide: %s" % (index, error))
                slide = _hint_slide(raw, index, error, seen)
            seen.add(slide.id)
            slides.append(slide)
        deck = cls(title=data.get("title", ""), slides=slides,
                   theme=PresentationTheme(**theme_data), size=size)
        deck._validate()
        return deck

    def __init__(self, title="", slides=None, theme=None, size=(1280, 720),
                 fps=60, asset_root="."):
        if not isinstance(size, (tuple, list)) or len(size) != 2:
            raise ValueError("size must be a (width, height) pair")
        self.title = title
        self.slides = list(slides or [])
        self.theme = theme if theme is not None else PresentationTheme()
        if not isinstance(self.theme, PresentationTheme):
            raise TypeError("theme must be a PresentationTheme")
        self.size = (_positive_int(size[0], "width"), _positive_int(size[1], "height"))
        self.fps = _positive_int(fps, "fps")
        self.asset_root = asset_root
        self.index = None
        self.current_id = None
        self.current_slide = None
        self.is_running = False
        self.elapsed = 0.0
        self._pending = None
        self._started = False
        self._closed = False
        self._scene_names = {}
        self._shutdown_hook = self.stop
        self._update_hook = self._update_frame
        self._held_keys = set()
        self._layout_size = None
        self._text_names = []
        self._warnings = set()
        self._scroll_offset = 0
        self._scroll_max = 0
        self._scroll_step = 1
        self._scroll_render = None
        self._layout_cache = {}
        self._adapter = None
        self.simulation_error = None

    @property
    def slide_count(self):
        return len(self.slides)

    def add(self, slide):
        if self._started:
            raise RuntimeError("slides cannot be added after start")
        if not isinstance(slide, Slide):
            raise TypeError("slide must be a Slide")
        self.slides.append(slide)
        return self

    def _validate(self):
        if not self.slides:
            raise ValueError("presentation must contain at least one slide")
        seen = set()
        for slide in self.slides:
            if not isinstance(slide, Slide):
                raise TypeError("slides must contain only Slide instances")
            if not isinstance(slide.id, str) or not slide.id.strip():
                raise ValueError("slide id must be a non-empty string")
            if slide.id in seen:
                raise ValueError("duplicate slide id: %s" % slide.id)
            seen.add(slide.id)
            _check_slide(slide)

    def _draw(self, ctx, slide):
        if pygame is None:
            raise RuntimeError("presentation rendering requires pygame")
        self._layout_size = None
        self._text_names = []
        self._warnings = set()
        self._scroll_offset = 0
        self._scroll_max = 0
        self._scroll_render = None
        self._background = fc.ENTITY("presentation_background", pos=(0, 0))
        self._layout(ctx, slide)
        # UI bindings run in the existing render pass, including immediately after a resize.
        def refresh(context):
            if tuple(context.window) != self._layout_size:
                self._layout(context, slide)
            return ""
        ui.UI_TEXT("presentation_resize", 0, 0, "", bind=refresh,
                   style={"bg": None, "border": None, "pad": 0})

    def _layout(self, ctx, slide):
        width, height = ctx.window
        if width <= 0 or height <= 0:
            return
        cache_key = (width, height, slide.layout, slide.title, slide.subtitle,
                     slide.text, tuple(slide.bullets or ()), slide.right_text,
                     tuple(slide.right_bullets or ()), self.theme.font,
                     self.theme.title_size, self.theme.body_size, self.theme.margin,
                     tuple(self.theme.background), tuple(self.theme.foreground),
                     tuple(self.theme.accent), repr(slide.table), repr(slide.chart),
                     slide.text_above, slide.text_below)
        cached = self._layout_cache.get(slide.id) if slide.layout != "simulation" else None
        if cached is not None and cached[0] == cache_key:
            self._layout_size = (width, height)
            for name in self._text_names:
                ui.UI_HIDE(name)
            self._text_names = []
            draw_calls, parts, render, scroll_max, scroll_step, warnings = cached[1:]
            self._warnings = set(warnings)
            self._scroll_max = scroll_max
            self._scroll_step = scroll_step
            self._scroll_offset = min(self._scroll_offset, scroll_max)
            self._scroll_render = render
            for args, kwargs in draw_calls:
                ui.UI_TEXT(*args, **kwargs)
                self._text_names.append(args[0])
            gfx.set_gfx(self._background, parts)
            if render is not None:
                render()
            return
        self._layout_size = (width, height)
        self._scroll_render = None
        self._scroll_max = 0
        self._warnings = set()
        viewport = ui.Viewport((0, 0, width, height), (0, 0, 1280, 720))
        scale = viewport.scale
        ox, oy, vw, vh = viewport.content
        parts = [gfx.P_RECT(0, 0, width, height, fill=(0, 0, 0), anchor="topleft"),
                 gfx.P_RECT(ox, oy, vw, vh, fill=self.theme.background, anchor="topleft")]
        # Accent rules are intentionally part of the slide, not global theme state.
        def rule(x, y, w, h):
            px, py = viewport.to_screen(x, y)
            parts.append(gfx.P_RECT(px, py, w * scale, h * scale,
                                    fill=self.theme.accent, anchor="topleft"))
        for name in self._text_names:
            ui.UI_HIDE(name)
        self._text_names = []
        font_path = None
        if self.theme.font is not None:
            font_path = pygame.font.match_font(self.theme.font)
            if font_path is None:
                raise ValueError("presentation font not found: %s" % self.theme.font)
        margin = self.theme.margin
        if margin * 2 >= 720 or margin * 2 >= 1280:
            raise ValueError("theme margin leaves no room for content")
        left, right, bottom = viewport.to_screen(margin, 720 - margin)[0], viewport.to_screen(1280 - margin, 0)[0], viewport.to_screen(0, 720 - margin)[1]
        gap = max(1, int(round(12 * scale)))

        def warn(field):
            key = (slide.id, field)
            if key not in self._warnings:
                self._warnings.add(key)
                print("Presentation overflow: slide %s, field %s" % key)

        widths = {}

        def text_width(font, text):
            key = (font, text)
            if key not in widths:
                widths[key] = font.size(text)[0]
            return widths[key]

        def wrap(text, font, available, field):
            lines = []
            for source in text.split("\n"):
                line = ""
                for word in source.split():
                    if text_width(font, word) > available:
                        if line:
                            lines.append(line)
                            line = ""
                        for char in word:
                            if line and text_width(font, line + char) > available:
                                lines.append(line)
                                line = ""
                            if field is not None and text_width(font, char) > available:
                                warn(field)
                            line += char
                        continue
                    candidate = (line + " " + word).strip()
                    if line and text_width(font, candidate) > available:
                        lines.append(line)
                        line = word
                    else:
                        line = candidate
                lines.append(line)
            return lines

        def sizes(low, high, theme_size, default):
            factor = theme_size * scale / default
            minimum = max(1, int(round(low * factor)))
            maximum = max(minimum, int(round(high * factor)))
            return range(maximum, minimum - 1, -1)

        font_sizes = {}

        def line_step(font):
            if slide.layout == "simulation":
                return font.get_linesize() + gap // 2
            return max(font.get_height(), font.get_linesize(),
                       font.get_ascent() - font.get_descent(),
                       int(round(font_sizes[font] * 1.3)))

        def paragraph_gap(font):
            return int(round(font_sizes[font] * 0.5))

        def text_lines(text, font, available, field):
            lines = wrap(text, font, available, field)
            offset = 0
            for index, line in enumerate(lines):
                yield line, offset
                offset += line_step(font)
                if not line and index < len(lines) - 1:
                    offset += paragraph_gap(font)

        def measure(text, font, available):
            lines = wrap(text, font, available, None)
            fits_width = all(text_width(font, line) <= available for line in lines)
            height = len(lines) * line_step(font)
            if slide.layout != "simulation":
                height += sum(1 for line in lines[:-1] if not line) * paragraph_gap(font)
            return height, fits_width

        title_range = sizes(56 if slide.layout == "title" else 44,
                            88 if slide.layout == "title" else 64,
                            self.theme.title_size, 56)
        body_range = sizes(30 if slide.layout == "title" else 26, 42,
                           self.theme.body_size, 30)
        top = viewport.to_screen(0, margin)[1]
        available_height = bottom - top
        indent = max(1, int(round(25 * scale)))
        columns = [(left, right - left, slide.text, slide.bullets, "text", "bullets")]
        if slide.layout == "two_columns":
            col_gap = 48 * scale
            col_width = (right - left - col_gap) / 2
            columns = [(left, col_width, slide.text, slide.bullets, "text", "bullets"),
                       (left + col_width + col_gap, col_width, slide.right_text,
                        slide.right_bullets, "right_text", "right_bullets")]

        def body_measure(font):
            heights = []
            fits = True
            for _, w, text, bullets, _, _ in columns:
                height = 0
                if bullets:
                    for bullet in bullets:
                        bullet_indent = (2 * max(1, int(round(font_sizes[font] * 0.125))) +
                                         int(round(font_sizes[font] * 0.4)))
                        part, ok = measure(bullet, font, w - bullet_indent)
                        height += part + int(round(font_sizes[font] * 0.4))
                        fits = fits and ok
                elif text:
                    height, ok = measure(text, font, w)
                    fits = fits and ok
                heights.append(height)
            return max(heights), fits

        # Prefer the largest heading that leaves room for the minimum body size,
        # then choose the largest body size that fits the remaining space.
        fonts = {}
        def get_font(size):
            if size not in fonts:
                fonts[size] = pygame.font.Font(font_path, size)
                font_sizes[fonts[size]] = size
            return fonts[size]

        body_size = body_range[-1]
        body_font = get_font(body_size)
        if slide.layout == "title":
            body_height, body_fits = (measure(slide.subtitle, body_font, right - left)
                                      if slide.subtitle else (0, True))
        else:
            body_height, body_fits = body_measure(body_font)
        title_size = title_range[-1]
        for candidate in title_range:
            font = get_font(candidate)
            title_height, title_fits = measure(slide.title, font, right - left)
            spacing = (gap * 2 if slide.layout == "simulation" else
                       (int(round(candidate * 0.3 + body_size * 0.75)) + max(1, int(round(3 * scale)))
                        if slide.layout != "title" else
                        int(round(body_size * 0.75)) if slide.subtitle else 0))
            if title_fits and body_fits and title_height + spacing + body_height <= available_height:
                title_size = candidate
                break
        title_font = get_font(title_size)
        title_height, _ = measure(slide.title, title_font, right - left)
        for candidate in body_range:
            font = get_font(candidate)
            if slide.layout == "title":
                body_height, body_fits = (measure(slide.subtitle, font, right - left)
                                          if slide.subtitle else (0, True))
            else:
                body_height, body_fits = body_measure(font)
            spacing = (gap * 2 if slide.layout == "simulation" else
                       (int(round(title_size * 0.3 + candidate * 0.75)) + max(1, int(round(3 * scale)))
                        if slide.layout != "title" else
                        int(round(candidate * 0.75)) if slide.subtitle else 0))
            if body_fits and title_height + spacing + body_height <= available_height:
                body_size = candidate
                break
        body_font = get_font(body_size)

        draw_calls = []

        def draw_line(text, x, y, font_size, color, centered=False):
            if not text:
                return
            name = "presentation_line_%d" % len(self._text_names)
            self._text_names.append(name)
            args = (name, x, y, text)
            kwargs = {"anchor": "top" if centered else "topleft", "font": font_path,
                      "size": font_size, "color": color, "pad": 0,
                      "style": {"font": font_path, "size": font_size, "color": color,
                                "pad": 0, "bg": None, "border": None}}
            if draw_calls is not None:
                draw_calls.append((args, kwargs))
            ui.UI_TEXT(*args, **kwargs)

        def block(text, field, font, font_size, color, x, y, available, limit, centered=False):
            lines = wrap(text, font, available, field)
            step = line_step(font)
            for index, line in enumerate(lines):
                if y + max(font.get_height(), font.get_linesize()) > limit:
                    warn(field)
                    break
                draw_line(line, x, y, font_size, color, centered)
                y += step
                if slide.layout != "simulation" and not line and index < len(lines) - 1:
                    y += paragraph_gap(font)
            return y

        if slide.layout == "title":
            sub_lines = wrap(slide.subtitle, body_font, right - left, "subtitle") if slide.subtitle else []
            total = measure(slide.title, title_font, right - left)[0]
            if sub_lines:
                total += int(round(body_size * 0.75)) + measure(slide.subtitle, body_font, right - left)[0]
            top = viewport.to_screen(0, margin)[1]
            y = max(top, oy + (vh - total) / 2)
            y = block(slide.title, "title", title_font, title_size, self.theme.foreground,
                      ox + vw / 2, y, right - left, bottom, True)
            if slide.subtitle:
                y = block(slide.subtitle, "subtitle", body_font, body_size, self.theme.accent,
                          ox + vw / 2, y + int(round(body_size * 0.75)), right - left, bottom, True)
            rule(580, (y + int(round(body_size * 0.5)) - oy) / scale, 120, 4)
        else:
            y = viewport.to_screen(0, margin)[1]
            # Reserve at least one body line where possible, even for an oversized title.
            title_limit = max(y, bottom - body_font.get_linesize() - gap * 3)
            if slide.layout != "simulation":
                title_limit = max(y, bottom - line_step(body_font) -
                                  int(round(title_size * 0.3 + body_size * 0.75)) -
                                  max(1, int(round(3 * scale))))
            y = block(slide.title, "title", title_font, title_size, self.theme.accent,
                      left, y, right - left, title_limit)
            if slide.layout == "simulation":
                y += gap * 2
                rule(margin, min(720 - margin, (y - oy) / scale - 12), 88, 3)
            else:
                # block returns the next baseline slot, not the bottom of the surface.
                y -= line_step(title_font) - max(title_font.get_height(), title_font.get_linesize())
                y += int(round(title_size * 0.3))
                rule(margin, min(720 - margin, (y - oy) / scale), 88, 3)
                y += max(1, int(round(3 * scale))) + int(round(body_size * 0.75))
            if slide.layout in ("content", "two_columns"):
                lines = []
                content_end = 0
                line_height = max(body_font.get_height(), body_font.get_linesize(),
                                  body_font.get_ascent() - body_font.get_descent())
                step = line_step(body_font)
                radius = max(1, int(round(body_size * 0.125)))
                indent = 2 * radius + int(round(body_size * 0.4))
                for x, w, text, bullets, text_field, bullets_field in columns:
                    cy = 0
                    entries = [(bullet, bullets_field, True) for bullet in bullets] if bullets else (
                        [(text, text_field, False)] if text else [])
                    for value, field, bullet in entries:
                        for index, (line, offset) in enumerate(text_lines(value, body_font, w - indent if bullet else w, field)):
                            lines.append((line, x + indent if bullet else x, cy + offset,
                                          x if bullet and index == 0 else None))
                            content_end = max(content_end, cy + offset + line_height)
                        cy += measure(value, body_font, w - indent if bullet else w)[0]
                        if bullet:
                            cy += int(round(body_size * 0.4))
                visible_height = max(0, bottom - y)
                self._scroll_max = max(0, content_end - visible_height)
                self._scroll_offset = min(self._scroll_offset, self._scroll_max)
                self._scroll_step = max(1, step // 2)
                fixed_names = list(self._text_names)
                fixed_parts = list(parts)

                def render_content():
                    for name in self._text_names[len(fixed_names):]:
                        ui.UI_HIDE(name)
                    self._text_names = list(fixed_names)
                    visible_parts = list(fixed_parts)
                    for line, x, line_y, bullet_x in lines:
                        screen_y = y + line_y - self._scroll_offset
                        if screen_y >= y and screen_y + line_height <= bottom:
                            draw_line(line, x, screen_y, body_size, self.theme.foreground)
                            if bullet_x is not None:
                                visible_parts.append(gfx.P_CIRCLE(bullet_x, screen_y + body_font.get_ascent() * 0.55,
                                                                  radius, fill=self.theme.accent,
                                                                  anchor="topleft"))
                    if self._scroll_max and visible_height > 0:
                        track = visible_height
                        thumb = min(track, max(4 * scale, track * track / content_end))
                        thumb_y = y + (track - thumb) * self._scroll_offset / self._scroll_max
                        visible_parts.append(gfx.P_RECT(right - max(2, 3 * scale), thumb_y,
                                                        max(2, 3 * scale), thumb,
                                                        fill=self.theme.accent, anchor="topleft"))
                    gfx.set_gfx(self._background, visible_parts)

                self._scroll_render = render_content
            elif slide.layout in ("table", "chart"):
                # Fit complete labels using the same font metrics and viewport as text slides.
                data = slide.table if slide.layout == "table" else slide.chart
                available = bottom - y
                pad = max(2, int(round(12 * scale)))
                chosen = None
                above = slide.text_above if slide.text_above.strip() else ""
                below = slide.text_below if slide.text_below.strip() else ""
                for candidate in range(body_size, 0, -1):
                    font = get_font(candidate)
                    step = line_step(font)
                    above_height = measure(above, font, right - left)[0] + gap if above else 0
                    below_height = measure(below, font, right - left)[0] + gap if below else 0
                    data_available = available - above_height - below_height
                    if slide.layout == "table":
                        headers, rows = data["headers"], data["rows"]
                        column_widths = [max([text_width(font, str(headers[i]))] +
                                      [text_width(font, str(row[i])) for row in rows]) + 2 * pad
                                  for i in range(len(headers))]
                        if sum(column_widths) <= right - left and (len(rows) + 1) * (step + pad) <= data_available:
                            chosen = (candidate, font, step, column_widths)
                            break
                    else:
                        labels = data["categories"]
                        values = data["values"]
                        slot = (right - left) / (len(labels) + 1.5)
                        axis = max([text_width(font, str(v)) for v in values] + [text_width(font, "0")]) + pad * 2
                        slot = (right - left - axis) / len(labels)
                        labels_fit = all(text_width(font, str(v)) + pad <= slot for v in list(labels) + list(values))
                        axis_fit = all(text_width(font, data.get(k, "")) <= right - left for k in ("x_label", "y_label"))
                        if labels_fit and axis_fit and data_available >= 7 * step + 4 * pad:
                            chosen = (candidate, font, step, axis)
                            break
                if chosen is None:
                    raise ValueError("slide %s: %s does not fit the available viewport" % (slide.id, slide.layout))
                size, font, step, dimensions = chosen
                if above:
                    y = block(above, "text_above", font, size, self.theme.foreground,
                              left, y, right - left, bottom) + gap
                data_bottom = bottom - (measure(below, font, right - left)[0] + gap if below else 0)
                if slide.layout == "table":
                    column_widths = dimensions
                    extra = (right - left - sum(column_widths)) / len(column_widths)
                    column_widths = [w + extra for w in column_widths]
                    line_color = tuple((self.theme.background[i] * 3 + self.theme.foreground[i]) // 4 for i in range(3))
                    header_color = tuple((self.theme.background[i] * 7 + self.theme.accent[i]) // 8 for i in range(3))
                    parts.append(gfx.P_RECT(left, y, right - left, step + pad, fill=header_color, anchor="topleft"))
                    numeric_columns = [any(isinstance(row[i], (int, float)) and not isinstance(row[i], bool) for row in rows) and
                                       all(isinstance(row[i], (int, float)) and not isinstance(row[i], bool) for row in rows)
                                       for i in range(len(headers))]
                    for row_index, row in enumerate([headers] + list(rows)):
                        x = left
                        row_y = y + row_index * (step + pad)
                        for index, value in enumerate(row):
                            text = str(value)
                            numeric = numeric_columns[index]
                            text_x = x + column_widths[index] - pad - text_width(font, text) if numeric else x + pad
                            draw_line(text, text_x, row_y + pad / 2, size, self.theme.accent if row_index == 0 else self.theme.foreground)
                            x += column_widths[index]
                        parts.append(gfx.P_RECT(left, row_y + step + pad - 1, right - left, max(1, scale), fill=line_color, anchor="topleft"))
                else:
                    labels, values = data["categories"], data["values"]
                    axis = dimensions
                    chart_left = left + axis
                    chart_right = right
                    chart_top = y + 2 * step + pad
                    chart_bottom = data_bottom - 2 * step - 2 * pad
                    low, high = min(0, min(values)), max(0, max(values))
                    if low == high:
                        high = 1
                    magnitude = max(abs(low), abs(high))
                    raw_step = (high / magnitude - low / magnitude) * (magnitude / 4)
                    if raw_step == 0:
                        raw_step = magnitude
                    power = 10 ** math.floor(math.log10(raw_step))
                    fraction = raw_step / power
                    tick_step = (1 if fraction <= 1 else 2 if fraction <= 2 else 5 if fraction <= 5 else 10) * power
                    low_tick = math.floor(low / tick_step)
                    high_tick = math.ceil(high / tick_step)
                    low, high = low_tick * tick_step, high_tick * tick_step
                    # Divide before subtracting to avoid overflow for large opposite-signed values.
                    magnitude = max(abs(low), abs(high))
                    low_scaled, high_scaled = low / magnitude, high / magnitude
                    span = high_scaled - low_scaled
                    def value_y(value):
                        return chart_bottom - (value / magnitude - low_scaled) / span * (chart_bottom - chart_top)
                    zero = value_y(0)
                    draw_line(data.get("y_label", ""), left, y, size, self.theme.foreground)
                    ticks = [i * tick_step for i in range(int(low_tick), int(high_tick) + 1)]
                    grid_color = tuple((self.theme.background[i] * 3 + self.theme.foreground[i]) // 4 for i in range(3))
                    for value in ticks:
                        label = "%g" % value
                        draw_line(label, chart_left - pad - text_width(font, label), value_y(value) - step / 2, size, self.theme.foreground)
                        parts.append(gfx.P_RECT(chart_left, value_y(value), chart_right - chart_left, max(1, scale), fill=grid_color, anchor="topleft"))
                    parts.append(gfx.P_RECT(chart_left, chart_top, max(1, scale), chart_bottom - chart_top, fill=self.theme.foreground, anchor="topleft"))
                    parts.append(gfx.P_RECT(chart_left, zero, chart_right - chart_left, max(1, scale), fill=self.theme.foreground, anchor="topleft"))
                    slot = (chart_right - chart_left) / len(labels)
                    for index, value in enumerate(values):
                        center = chart_left + (index + 0.5) * slot
                        end = value_y(value)
                        parts.append(gfx.P_RECT(center - slot * 0.3, min(zero, end), slot * 0.6, abs(zero - end), fill=self.theme.accent, anchor="topleft"))
                        label_y = end - step if value >= 0 else max(chart_top, end - step)
                        draw_line(str(value), center, label_y, size, self.theme.foreground, True)
                        draw_line(labels[index], center, chart_bottom + pad, size, self.theme.foreground, True)
                    draw_line(data.get("x_label", ""), (chart_left + chart_right) / 2, chart_bottom + pad + step, size, self.theme.foreground, True)
                if below:
                    below_y = (y + (len(rows) + 1) * (step + pad) + gap
                               if slide.layout == "table" else data_bottom + gap)
                    block(below, "text_below", font, size, self.theme.foreground,
                          left, below_y, right - left, bottom)
                self._scroll_offset = 0
            else:
                self._scroll_offset = 0
        if self._warnings:
            warning = "Overflow: %s / %s" % (slide.id, ", ".join(sorted(field for sid, field in self._warnings if sid == slide.id)))
            warning_size = max(1, int(round(18 * scale)))
            warning_font = pygame.font.Font(font_path, warning_size)
            # Keep even long IDs inside the viewport; the full ID is also reported on stdout.
            while warning and warning_font.size(warning)[0] > vw - 8 * scale:
                warning = warning[:-1]
            draw_line(warning, ox + 4 * scale, oy + vh - warning_font.get_linesize(),
                      warning_size, self.theme.accent)
        gfx.set_gfx(self._background, parts)
        if slide.layout != "simulation":
            self._layout_cache[slide.id] = (cache_key, list(draw_calls), parts,
                                            self._scroll_render, self._scroll_max,
                                            self._scroll_step, set(self._warnings))
        draw_calls = None
        if self._scroll_render is not None:
            self._scroll_render()

    def _build(self, slide):
        @fc.SCENE_BUILD(self._scene_names[slide.id])
        def build(ctx):
            self.index = self.slides.index(slide)
            self.current_id = slide.id
            self.current_slide = slide
            self._draw(ctx, slide)
            if slide.layout == "simulation":
                try:
                    adapter = slide.simulation()
                    if not isinstance(adapter, SimulationAdapter):
                        raise TypeError("factory must return a SimulationAdapter")
                    self._adapter = adapter
                    adapter.enter(ctx)
                except Exception as exc:
                    self.simulation_error = exc
                    try:
                        self._leave_simulation()
                    except Exception as cleanup_error:
                        raise RuntimeError("slide %s: enter failed (%s); leave failed (%s)" %
                                           (slide.id, exc, cleanup_error)) from exc
                    raise RuntimeError("slide %s: simulation factory or enter failed: %s" %
                                       (slide.id, exc)) from exc

    def _update(self, dt):
        if not self.is_running:
            return
        target = self._pending
        self._pending = None
        if target is not None and target != self.index:
            self._scroll_offset = 0
            self._scroll_max = 0
            self._scroll_render = None
            self._leave_simulation()
            fc.GOTO(self._scene_names[self.slides[target].id])
            self.index = target
            self.current_id = self.slides[target].id
            self.current_slide = self.slides[target]

    def _update_frame(self, events, dt):
        if not self.is_running:
            return
        self.elapsed += max(0.0, float(dt))
        for event in events:
            self._event(event)
        self._update(dt)

    def _event(self, event):
        if pygame is None:
            return
        if self.current_slide is not None and self.current_slide.layout in ("content", "two_columns"):
            amount = 0
            if getattr(event, "type", None) == pygame.MOUSEWHEEL:
                amount = -getattr(event, "y", 0) * self._scroll_step
            elif getattr(event, "type", None) == pygame.KEYDOWN:
                if getattr(event, "key", None) == pygame.K_DOWN:
                    amount = self._scroll_step
                elif getattr(event, "key", None) == pygame.K_UP:
                    amount = -self._scroll_step
            if amount and self._scroll_render is not None:
                offset = max(0, min(self._scroll_max, self._scroll_offset + amount))
                if offset != self._scroll_offset:
                    self._scroll_offset = offset
                    self._scroll_render()
        key = getattr(event, "key", None)
        if key not in (pygame.K_PAGEDOWN, pygame.K_PAGEUP):
            return
        if getattr(event, "type", None) == pygame.KEYUP:
            self._held_keys.discard(key)
            return
        if getattr(event, "type", None) != pygame.KEYDOWN or key in self._held_keys:
            return
        self._held_keys.add(key)
        if key == pygame.K_PAGEDOWN:
            self.next()
        else:
            self.previous()

    def start(self):
        global _active_presentation
        if self._started:
            raise RuntimeError("presentation can only be started once")
        self._validate()
        if _active_presentation is not None:
            raise RuntimeError("a presentation is already active")
        _active_presentation = self
        self._started = True
        self.is_running = True
        try:
            fc.GAME(self.title, window=self.size, fps=self.fps, background=self.theme.background)
            for slide in self.slides:
                scene = "presentation_%d_%s" % (id(self), slide.id)
                self._scene_names[slide.id] = scene
                self._build(slide)
            fc.ON_UPDATE(self._update_hook)
            fc.ON_SHUTDOWN(self._shutdown_hook)
            first_scene = self._scene_names[self.slides[0].id]
            fc.SCENE(first_scene)
            return fc.START(first_scene)
        finally:
            self.stop()

    def next(self):
        if self.index is None or (self._started and not self.is_running):
            return False
        base = self._pending if self._pending is not None else self.index
        target = min(base + 1, len(self.slides) - 1)
        self._pending = None if target == self.index else target
        return target != base

    def previous(self):
        if self.index is None or (self._started and not self.is_running):
            return False
        base = self._pending if self._pending is not None else self.index
        target = max(base - 1, 0)
        self._pending = None if target == self.index else target
        return target != base

    def goto(self, slide_id):
        for index, slide in enumerate(self.slides):
            if slide.id == slide_id:
                if not self.is_running or self.index is None:
                    raise RuntimeError("presentation is not running")
                if index == self.index:
                    self._pending = None
                    return True
                self._pending = index
                return True
        raise ValueError("unknown slide id: %s" % slide_id)

    def _leave_simulation(self):
        adapter = self._adapter
        self._adapter = None
        if adapter is not None:
            try:
                adapter.leave()
            except Exception as exc:
                self.simulation_error = exc
                raise RuntimeError("slide %s: simulation leave failed: %s" %
                                   (self.current_id, exc)) from exc

    def pause_simulation(self):
        if self._adapter is not None:
            return self._adapter.pause()

    def resume_simulation(self):
        if self._adapter is not None:
            return self._adapter.resume()

    def reset_simulation(self):
        if self._adapter is not None:
            return self._adapter.reset()

    def stop(self):
        global _active_presentation
        if self._closed or not self.is_running:
            return
        self._closed = True
        self.is_running = False
        self._pending = None
        fc.OFF_UPDATE(self._update_hook)
        fc.OFF_SHUTDOWN(self._shutdown_hook)
        if _active_presentation is self:
            _active_presentation = None
        try:
            self._leave_simulation()
        except Exception as exc:
            # The core shutdown hook catches exceptions; retain and report the failure.
            print(str(exc))
            raise
        finally:
            fc.FC_STOP()
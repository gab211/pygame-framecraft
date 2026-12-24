# UI API (`frameCraftUI`)

UI provides integer-pixel layout helpers, text, charts and display compositions. Registries are module-level. Rendering requires a Pygame-compatible drawing/font API; failures in optional drawing paths are generally skipped. Screen origin is top-left, x right/y down.

## Contents

- [Responsive layout](#responsive-layout)
- [Viewport](#viewport)
- [Text items](#text-items)
- [Styles, states and themes](#styles-states-and-themes)
- [Dashboard components](#dashboard-components)
- [LineChart](#linechart)
- [Drawing and lifecycle](#drawing-and-lifecycle)
- [Virtual buttons](#virtual-buttons)

## Responsive layout

Rectangles use `(x,y,width,height)` integer tuples. Width and height must be nonnegative; negative sizes and booleans are rejected. The allocator mutates its remaining rectangle.

| API | Signature | Return / behavior |
|---|---|---|
| `Layout` | `Layout(width,height,padding=0)` | New allocator; all values nonnegative integers. Padding is clamped to half dimensions. |
| `remaining` | `remaining(self)` | Current remaining rect. |
| `is_portrait` | `is_portrait(self)` | `height > width`. |
| `top/bottom/left/right` | `top(self,size)`, `bottom(self,size)`, `left(self,size)`, `right(self,size)` | Consumes and returns strip rect. `size` is nonnegative integer pixels or integer percentage string from `"0%"` to `"100%"`. |
| `Row` | `Row(rect,count,gap=0,weights=None)` | Horizontal cells; positive count, nonnegative gap, optional positive integer weights matching count. |
| `Column` | `Column(rect,count,gap=0,weights=None)` | Vertical cells; same validation. |
| `Grid` | `Grid(rect,cols,rows,gap=0)` | Row-major equal cells. |
| `Inset` | `Inset(rect,padding)` | Inner rect; padding clamped to half width/height. |
| `Anchor` | `Anchor(rect,width,height,anchor="center")` | Rect clamped to container and positioned at named anchor. |
| `Wrap` | `Wrap(rect,count,min_width,row_height,gap=0)` | Row-major wrapped cell list; insufficient height raises `ValueError`. |

Anchor values: `topleft`, `top`, `topright`, `left`, `center`, `right`, `bottomleft`, `bottom`, `bottomright`. Use these helpers against the actual window size; returned rect can be passed directly to `frameCraft.VBUTTON`.

## Viewport

`Viewport(rect,world)` expects two `(x,y,w,h)` integer rectangles and positive world width/height. It preserves aspect ratio and centers content within `rect`.

| Method | Signature | Return |
|---|---|---|
| `to_screen` | `to_screen(self,x,y)` | Screen-coordinate pair. |
| `to_world` | `to_world(self,x,y)` | World-coordinate pair. |
| `contains` | `contains(self,px,py)` | Boolean; content bounds are half-open. |

## Text items

```python
UI_TEXT(name, x, y, text="", anchor="topleft", z=0, space="screen", entity=None,
        bind=None, fmt=None, font=None, size=18, color=(255,255,255),
        bg=None, border=None, border_w=1, pad=4, alpha=255, visible=True,
        style=None, state=None, states=None, selected=False, disabled=False,
        hovered=False, pressed=False)
```

Creates or updates and returns a `TextItem`. `space` is `screen` or `entity`; entity-space coordinates are offsets from the named entity center. Anchors are the nine values listed above. `bind` may be `None`, a `ctx.vars` key string, callable receiving `ctx`, `("var",key)`, or `("entity",name,attribute)`. `fmt` may be `None`, a string containing `{v}`, or callable receiving the resolved value. Empty/whitespace text is not drawn.

`UI_HIDE(name,visible=False)` changes visibility if item exists. There are no public `UI_SHOW` or `UI_REMOVE` functions in this module.

## Styles, states and themes

The base style keys are `font`, `size`, `color`, `bg`, `border`, `border_w`, `pad`, `alpha`. Optional visual-effect keys: `transition_duration`, `bg_alpha`, `radius`, `shadow`, `bevel`, `inset`, `gradient_h`, `gradient_v`, `glow`. Effects are opt-in. Effect rendering is bounded: gradients at most 32 strips, radius at most 64 and half box dimensions, glow up to three outlines, cached surfaces up to 48 entries. Alpha may fall back to opaque when host surfaces do not support per-pixel alpha.

State names: `normal`, `hover`, `pressed`, `selected`, `disabled`. State resolution priority: disabled > pressed > hover > selected > normal. Style merge precedence is item defaults → active theme → `style` → selected entry in `states` → explicit `state` override. Dictionaries are copied.

| API | Signature | Return / behavior |
|---|---|---|
| `UI_THEME` | `UI_THEME(style=None)` | No argument returns copy of current theme; Dict argument replaces and returns a copy. |
| `UI_THEME_REGISTER` | `UI_THEME_REGISTER(name,style)` | Registers copied named theme and returns copy. |
| `UI_THEME_PRESET` | `UI_THEME_PRESET(name)` | Applies `dark`, `light`, or registered theme; unknown name raises `ValueError`. |

`dark` and `light` are built-in presets. Theme is global to the UI module and persists across Core scene reset; select it intentionally in each scene builder. `transition_duration` is seconds and interpolates RGB when resolved target color changes; nonpositive duration applies immediately. `UI_DRAW(screen,ctx,dt=None)` uses `ctx.dt` if `dt` omitted.

## Dashboard components

All component rects are screen-pixel `(x,y,w,h)` and must have positive dimensions unless noted. They create presentation only, not pointer hit targets.

| API | Signature | Return / notes |
|---|---|---|
| `Panel` | `Panel(name,rect,entity,title=None,style=None,z=0)` | GFX background parts; optional title `UI_TEXT`. Style keys `bg,border,border_w,pad,size,color`. Sets `entity.data["gfx_screen_space"]`. |
| `Metric` | `Metric(name,rect,label,bind,style=None,fmt=None,z=0)` | Returns bound value text item; label is separate. Style `label_size,label_color,value_offset,size,color`. |
| `Status` | `Status(name,rect,bind,style=None,fmt=None,z=0)` | Returns text item. Style `size,color,bg,border,border_w,pad`. |
| `Legend` | `Legend(name,rect,entity,entries,style=None,z=0)` | Returns GFX swatch parts; entries are `(label,color)` pairs. Style `size,color`. |
| `ProgressBar` | `ProgressBar(name,rect,entity,value,axis,style=None,z=0)` | Returns GFX parts; axis must be `BarAxis`; style `bg,border,border_w,color`. |
| `BarAxis` | `BarAxis(minimum,maximum,unit="")` | Shared numeric scale. Bounds numeric and ordered; effective range includes zero; all-zero becomes `[-1,1]`. |
| `position` | `position(self,value,rect)` | Clamped rounded x coordinate. |
| `zero` | `zero(self,rect)` | x coordinate of zero. |

Dashboard functions that receive an entity mutate its GFX description. Call them during setup or when data changes, not on every draw.

## LineChart

`LineChart(name,rect,title="",unit="",limit=200,minimum=None,maximum=None,style=None,z=0)` registers a screen-space chart. Limit is a positive integer; numeric bounds are finite and minimum must be less than maximum. Charts draw in insertion order after all text items, regardless of equal-z ordering; z is used to order charts among charts and text among text.

| Method | Signature | Return / behavior |
|---|---|---|
| `add` | `add(self,x,y,series="value")` | `self`; append finite point, retain at most limit. |
| `set_points` | `set_points(self,points,series="value")` | `self`; replace with validated coordinate pairs, retain latest limit. |
| `set_color` | `set_color(self,series,color)` | `self`; RGB sequence, first three integer channels 0–255. |
| `get_points` | `get_points(self,series="value")` | Copy of point list. |
| `set_rect` | `set_rect(self,rect)` | `self`; rect is four integers, nonnegative dimensions. |
| `clear` | `clear(self,series=None)` | `self`; clear one or all series. |
| `show` | `show(self,visible=True)` | `self`; set visible. |
| `remove` | `remove(self)` | Removes chart from registry. |

Chart style includes `line_width,font_size,title_size,padding,grid,legend`, colors (`bg,border,grid_color,text_color,axis_color,zero_color`) and `font`. Histories should be bounded with `limit`.

## Drawing and lifecycle

`UI_RESET()` clears text and chart registries and draw order; it does not clear registered themes or active theme. `UI_DRAW(screen,ctx,dt=None)` draws visible text and charts in their separate ascending-z passes; text is drawn first, then charts. Registration order is stable within each pass. Core invokes UI reset during scene rebuild and draws UI after scene graphics and virtual buttons.

## Virtual buttons

Virtual buttons belong to `frameCraft`, not this module. Layout helper results can be passed as `fc.VBUTTON(...,rect,...)`. Use the same calculated rectangle for adjacent UI labels; `VBUTTON_SHOW` controls visibility/pointer input, while `VBUTTON_ENABLE` disables the shared action from both pointer and keyboard. UI elements do not create hit regions.
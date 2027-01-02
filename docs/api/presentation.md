# frameCraft Presentation API

`frameCraftPresentation` combines classic slides and interactive frameCraft scenes. It uses the Core runtime and a compatible Pygame host. Python and JSON support the same six layouts: `title`, `content`, `two_columns`, `table`, `chart`, and `simulation`. Image slides and CSV loading are not implemented.

## Python API

```python
from frameCraftPresentation import Presentation, PresentationTheme, Slide

deck = Presentation(title="Experiment", theme=PresentationTheme(preset="light"), slides=[
    Slide("intro", "title", "An experiment", subtitle="PageDown to continue"),
    Slide("results", "table", "Results", table={
        "headers": ["Trial", "Distance"], "rows": [["A", 12], ["B", 18]]
    }, text_below="Compare the trials."),
])
deck.start()
```

### Slide

`Slide(id, layout, title="", subtitle="", text="", bullets=None, image=None, chart=None, simulation=None, right_text="", right_bullets=None, table=None, text_above="", text_below="")` stores these arguments as attributes. IDs must be unique nonempty strings. Text fields are strings; bullets are lists or tuples of strings. `subtitle` belongs to `title`; `text` or `bullets` to `content` or `two_columns`; `right_text` or `right_bullets` only to `two_columns`. In Python, nonempty text and bullets on the same side cannot be combined. `image` must be `None`: image rendering is not implemented. Data and simulation fields are restricted to their respective layouts. `text_above` and `text_below` are optional table/chart annotations.

### PresentationTheme

`PresentationTheme(preset="dark", background=None, foreground=None, accent=None, font=None, title_size=56, body_size=30, margin=48)` exposes these attributes. Presets are `dark` and `light`; colors are RGB triples of integers 0–255. Font is a system font name resolved by Pygame, or `None` for the default; an unavailable font raises `ValueError` during layout. Sizes are positive integers and margin is nonnegative, in logical units. An excessively large margin raises a layout error. Sizes scale the adaptive ranges, rather than forcing a single size.

### Presentation

`Presentation(title="", slides=None, theme=None, size=(1280, 720), fps=60, asset_root=".")` accepts slides, a `PresentationTheme`, positive integer window dimensions and FPS. `asset_root` is stored but currently does not load or resolve assets. Public state: `title`, `slides`, `theme`, `size`, `fps`, `asset_root`, `index`, `current_id`, `current_slide`, `is_running`, `elapsed` (seconds), `simulation_error`, and read-only `slide_count`.

- `add(slide)` appends before start and returns the deck.
- `start()` validates, creates scenes and invokes `frameCraft.START()`. A deck starts only once and only one presentation can be active. Runtime ownership depends on the host.
- `next()` / `previous()` queue a transition at a safe update point and return whether the target changed; navigation stops at the ends. `goto(slide_id)` queues an ID and returns `True`; unknown IDs raise `ValueError`, and navigation by ID requires a running deck.
- `pause_simulation()`, `resume_simulation()`, `reset_simulation()` delegate to the active adapter, returning its result, or do nothing when there is none.
- `stop()` unregisters presentation hooks, leaves the active adapter and calls `frameCraft.FC_STOP()`. It is also registered as a Core shutdown hook and called in `start()` cleanup. A stopped deck cannot be restarted.
- `Presentation.from_json(path, simulations=None)` loads the schema below. `simulations` maps names to parameterless adapter factories; JSON never imports Python code.

## JSON schema and complete example

The root object requires `schemaVersion` equal to `"1.0"` and a nonempty `slides` array. Optional `title` is a string (default empty), `size` is an array of two positive integers (default `[1280, 720]`), and `theme` is an object. Theme keys are `preset`, `background`, `foreground`, `accent`, `font`, `title_size`, `body_size`, `margin`, with the types and defaults above; JSON RGB colors are arrays and an empty font string selects the default. `fps` and `asset_root` are not JSON fields.

Each slide requires a unique nonempty string `id` and `layout`; `title` is an optional string. Layout-specific fields:

| layout | fields |
| --- | --- |
| `title` | `subtitle`: string |
| `content` | `text`: string or `bullets`: array of strings |
| `two_columns` | `text` or `bullets`; `right_text`: string or `right_bullets`: array of strings |
| `table` | `table`: object with nonempty `headers` array of single-line strings and `rows` array of arrays of equal length; cells are single-line strings or numbers, not booleans. Optional slide strings `text_above`, `text_below`. |
| `chart` | `chart`: object with nonempty `categories` array of single-line strings, `values` array of equally many finite numbers (not booleans), and optional single-line string `x_label`, `y_label`. Optional slide strings `text_above`, `text_below`. |
| `simulation` | `simulation`: nonempty string key in the supplied factory mapping. |

```json
{
  "schemaVersion": "1.0",
  "title": "Experiment",
  "size": [1280, 720],
  "theme": {"preset": "dark", "accent": [90, 200, 220]},
  "slides": [
    {"id": "intro", "layout": "title", "title": "Experiment", "subtitle": "Explore and compare"},
    {"id": "plan", "layout": "content", "title": "Plan", "bullets": ["Run trials", "Compare results"]},
    {"id": "compare", "layout": "two_columns", "title": "Compare", "text": "Trial A", "right_bullets": ["Trial B", "Observe differences"]},
    {"id": "data", "layout": "table", "title": "Measurements", "table": {"headers": ["Trial", "Distance"], "rows": [["A", 12], ["B", 18]]}, "text_above": "Recorded results", "text_below": "B travelled farther."},
    {"id": "plot", "layout": "chart", "title": "Distance", "chart": {"categories": ["A", "B"], "values": [12, 18], "x_label": "Trial", "y_label": "Distance"}, "text_below": "Values from the table."},
    {"id": "live", "layout": "simulation", "title": "Interactive experiment", "simulation": "ball"}
  ]
}
```

For a working mapping use `from ball import BallExperiment` and `Presentation.from_json("presentation.json", simulations={"ball": BallExperiment}).start()`; the repository's `examples/presentation_json/ball.py` supplies that adapter. Paths passed to `from_json` are opened relative to the process working directory, not the JSON file. The loader does not load external data or images: application code must read and transform data into table/chart arrays before constructing Python slides. Bars support positive and negative values around zero. Labels and cells are single-line; table/chart content is fitted, not scrolled, and a `ValueError` is raised during rendering if it cannot fit, even at the smallest size.

Unknown root, theme, or layout-specific slide fields are warned about and ignored; `null` optional fields are ignored. If JSON specifies nonempty text and bullets on the same side, bullets win with a warning. Invalid individual slides, including unknown simulation names and duplicate IDs, are replaced by hint slides with a warning. Invalid JSON, unsupported schema version, invalid root settings, missing files, or invalid top-level slide arrays raise errors; JSON is not modified. Python-created invalid slides instead raise on validation.

## Simulation adapters

Subclass `SimulationAdapter`; its `enter(context)`, `pause()`, `resume()`, `reset()`, `leave()` methods are no-ops by default. Supply a parameterless factory returning a fresh instance. `enter` receives the real Core context and registers scene-local entities, UI and `fc.RULE` callbacks; do not start a second event loop. Implement pause and reset behavior explicitly; delegation does not pause Core. A `frameCraftSim.Simulation` can be updated by one rule calling `simulation.update(context.dt)`; avoid a second update if it is already installed.

Leaving a slide calls `leave()` at most once per instance, then the new scene is built. Re-entering creates a new adapter, restarting its state rather than restoring it. Failed factory/enter and leave operations are reported; failed `enter` attempts cleanup, and `simulation_error` records lifecycle errors. Shutdown also leaves the adapter; Core catches shutdown-hook exceptions, while the error is recorded and reported. See `examples/presentation_simulation/main.py` and `examples/presentation_json/ball.py` for complete adapters.

## Layout, input and compatibility

PageDown/PageUp navigate; held keys do not repeatedly advance until released. Long `content` and `two_columns` bodies scroll with the mouse wheel or Up/Down; the heading stays fixed, columns scroll together, and slide changes reset the offset. Other layouts do not scroll. Text wraps, font sizes adapt, and resize triggers relayout; oversized titles or other overflow can be clipped with a warning. Layout results are cached for non-simulation slides and font/measurement work is cached where supported. Extensive text can still have comparatively slow initial layout under Skulpt; keep slides concise.

Slide backgrounds and text use a proportional 1280×720 logical viewport with letterboxing. Simulation entities and Core UI use actual window pixels, not automatic slide scaling. Use `frameCraftUI.Viewport` explicitly when needed; check `contains(x, y)` before converting pointer coordinates with `to_world(x, y)`. Inputs are not filtered from adapters, so avoid binding PageUp/PageDown for simulation controls.

CPython with Pygame is the standalone path; CodeRoom Studio provides a browser-based Skulpt/Pygame host. Host support and available files/fonts vary, and compatibility of every Pygame feature is not guaranteed. Avoid unsupported desktop-only Pygame calls and provide files through the host's available filesystem. CodeRoom-specific host functionality is not part of this library.

# Traffic Lab

A top-down procedural intersection lesson featuring timed traffic lights, four approaching vehicles, lead-vehicle sensing, programmable acceleration/braking, and selectable safe or deliberately unsafe driving.

## Run

From the repository root: `python -m pip install -e .` then `python examples/traffic_lab/main.py`.

## Controls

- Space: pause/resume.
- A: switch between safe and unsafe autopilot; unsafe mode demonstrates collisions.
- R: reset.

The status display counts successful intersection entries and collisions. The compact `drive_vehicle(vehicle, lead_distance, light_red, unsafe)` function is the student-editable controller. Crash bursts use built-in GFX sparks, dust, and smoke effects; all road and vehicle graphics are procedural.

Updates and rendering run within frameCraft's managed scene lifecycle. No external assets or dependencies are added. See [Core API](../../docs/api/core.md), [GFX API](../../docs/api/gfx.md), and [Physics API](../../docs/api/physics.md).
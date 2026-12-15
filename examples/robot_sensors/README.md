# Robot Sensors

A procedural top-down robot demonstration using three `frameCraftPhysics` raycasts to sense a static obstacle course.

## Run

From the repository root: `python -m pip install -e .` then `python examples/robot_sensors/main.py`.

## Controls

- Arrow keys: drive and steer.
- A: toggle the simple obstacle-avoidance autopilot.
- R: reset.

Sensor ranges are displayed in metres. The small `autopilot(readings)` function returns steering and throttle commands. Rendering and updates use frameCraft's managed scene lifecycle; no external assets are used.

See [Physics API](../../docs/api/physics.md), [Core API](../../docs/api/core.md), and [GFX API](../../docs/api/gfx.md).
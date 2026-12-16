# Traffic Lab

A top-down intersection experiment with three scenarios: controlled traffic, an offset side impact, and a red-light crash. The vehicles, traffic signals and road are drawn procedurally; all vehicle movement and impacts are simulated by `frameCraftPhysics` with zero gravity. Impact speed, collision impulse, crossings, crashes, rotation and post-impact skid marks make the outcomes observable.

## Run

From the repository root: `python -m pip install -e .` then `python examples/traffic_lab/main.py`.

## Controls

- 1: controlled traffic with timed signals.
- 2: offset side-impact experiment.
- 3: red-light crash experiment.
- A: toggle the automatic scenario showcase.
- Space: pause/resume; R: repeat the current scenario.

Controlled traffic reports successful crossings and uses stop-line braking and traffic-signal phases. The impact scenarios report approach speed and normal impulse; crashes show GFX sparks, dust, smoke and other effects. Automatic mode cycles the scenarios; with it off, impact scenes replay so they can be inspected.

Updates and rendering run within frameCraft's managed scene lifecycle. No external assets or dependencies are added. See [Core API](../../docs/api/core.md), [GFX API](../../docs/api/gfx.md), and [Physics API](../../docs/api/physics.md).
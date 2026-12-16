# Braking Lab

An interactive experiment comparing reaction distance, friction-limited braking distance and total stopping distance. Adjust initial speed, reaction time, vehicle mass, hazard distance and friction, or choose dry, wet and icy road presets. Start the run to see the car react, brake and either stop safely or collide with a stationary target. The experiment reports measured distances, impact speed and collision impulse, with rigid-body motion and illustrative effects after impact.

## Run

From the repository root, install the checkout if needed with `python -m pip install -e .`, then run `python examples/braking_lab/main.py`.

## Controls

- Space: start or repeat the experiment; P: pause/resume during a run; R: reset.
- Left/Right: decrease/increase initial speed.
- Down/Up: decrease/increase reaction time.
- J/K: decrease/increase vehicle mass.
- O/L: decrease/increase distance to the hazard.
- F/G: decrease/increase the friction coefficient.
- 1/2/3: choose dry, wet or icy road presets.

Settings can be changed before a run and are locked while it is in progress. The idealized model uses friction force `mu * mass * g`, so deceleration is `mu * g` and vehicle mass cancels from the predicted braking distance. Reaction and braking distances are displayed separately alongside the measured travel distance. Graphics are procedural; run from the repository root with `python examples/braking_lab/main.py` after installing the checkout if needed.
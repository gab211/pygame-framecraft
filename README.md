# frameCraft

**Build. Simulate. Explore.**

A lightweight educational framework built on top of Pygame for 2D games, interactive simulations and scientific exploration.

**frameCraft** is designed for teaching, learning and beginner-friendly Python development. It provides a compact API for scenes, entities, input, collision handling, graphics and UI while keeping the underlying logic easy to understand. Its Physics and Sim extensions bring reusable physical models and declarative learning environments to mathematics, physics, computer science and other STEM subjects.

Established frameCraft game code can run:

- locally with standard **CPython + Pygame**
- inside **CodeRoom** using its pygame-compatible host runtime

> frameCraft is an independent educational project. It is not affiliated with or maintained by the Pygame project.

> **Development status:** frameCraftPhysics and frameCraftSim are initial development extensions; SimSpec 0.1 is experimental. Their availability on PyPI and compatibility with the actual CodeRoom/Skulpt host are not yet confirmed. Existing game APIs remain unchanged.

## Website

For documentation, educational resources and more information, visit the official CodeRoom website:

**[frameCraft on CodeRoom](https://www.coderoom.eu/en/framecraft/)**

## Installation

Install the published frameCraft package from PyPI:

```bash
pip install pygame-framecraft
```

Pygame is installed as a package dependency. Use frameCraft in Python with:

```python
import frameCraft as fc
```

The PyPI distribution is named `pygame-framecraft`, while the Python module intentionally remains `frameCraft`.

For the new Physics and Sim modules, use the repository development installation described below until a release containing both extensions is published.

## Quick start — a game

```python
import frameCraft as fc

fc.GAME(
    "frameCraft Test",
    window=(640, 400),
    fps=60
)

fc.SCENE("main")

@fc.SCENE_BUILD("main")
def build(ctx):
    fc.ENTITY("player", (320, 200), tag="player")
    fc.RECT("player", 40, 40)

fc.START()
```

Save as `main.py` and run normally:

```bash
python main.py
```

## How frameCraft works

Typical frameCraft programs consist of:

1. A game configuration.
2. One or more scenes.
3. Entities placed inside those scenes.
4. Graphics and UI elements.
5. Input bindings.
6. Update and game logic.

The framework handles the surrounding runtime while the game itself remains regular Python code. Simulations can additionally use physical bodies, force models, measurements and declarative experiment definitions.

## Standalone and hosted execution

For normal local Python development, start the game with `fc.START()`. frameCraft creates and manages the Pygame window and standalone game loop.

For hosted environments such as CodeRoom, the host can retain ownership of the outer game loop through:

```python
fc.FC_BOOT(scene)
fc.FC_STEP(events, dt)
fc.FC_DRAW(screen)
```

Both execution modes use the same frameCraft implementation and game logic. Do not start a second game loop when the host owns it.

## Modules and architecture

| Component | Role | Python module |
| --- | --- | --- |
| frameCraft Core | Scenes, entities, input, collision handling and runtime | `frameCraft.py` |
| frameCraftGFX | Graphics and geometry | `frameCraftGFX.py` |
| frameCraftUI | User interface and text | `frameCraftUI.py` |
| frameCraftPhysics | Physics Engine | `frameCraftPhysics.py` |
| frameCraftSim | Simulation Framework | `frameCraftSim.py` |
| SimSpec | Declarative Simulation Specification | Interpreted by `frameCraftSim.py` |

SimSpec is a specification, not a separate Python module.

```text
SimSpec (declarative content)
    |
frameCraftSim
    |-- frameCraftPhysics (physical models)
    |-- frameCraft Core (scenes and runtime)
            |-- frameCraftGFX
            |-- frameCraftUI
            |-- Pygame / CodeRoom host
```

The Physics Engine can run independently without importing Pygame or frameCraft. The current Simulation Framework uses it for physical models; graphical simulations reuse the existing Core, GFX and UI APIs. Core retains ownership of the game loop. `EntityBinding` synchronizes physical positions to screen coordinates and keeps graphical entity velocity at zero to avoid double integration. No modifications to the three established modules are required by the initial extensions.

## frameCraftPhysics — Physics Engine

A small pure-Python 2D engine with no external physics dependencies, intended for transparent and reusable educational models.

### Quick start — physics without graphics

```python
import frameCraftPhysics as ph

world = ph.World(gravity=(0, -9.81))
ball = world.add('ball', ph.Circle(position=(0, 10), radius=0.25,
                                  velocity=(5, 0), mass=1))
for i in range(120):
    world.tick()
print(world.time, ball.x, ball.y, ball.kinetic_energy())
```

### Features and API

- Dynamic and static circles and axis-aligned boxes; circle-circle, circle-box and box-box contacts.
- Uniform gravity, forces, impulses, linear drag, restitution and approximate Coulomb contact friction.
- Damped springs, softened pairwise gravitational attraction and custom force functions.
- Fixed simulation time steps, kinetic energy, momentum and contact information.
- Optional rectangular world boundaries and graphical entity binding.

| API | Purpose |
| --- | --- |
| `World(gravity, fixed_dt, max_steps, ...)` | Create a physical world |
| `world.add(name, body)` | Register a body |
| `world.tick()` | Advance one fixed time step (default 1/120 s) |
| `world.step(dt)` | Accumulate elapsed seconds and perform bounded fixed steps |
| `world.add_force(model)` | Register a persistent force function |
| `body.apply_force(force)` | Apply a force for the next fixed step |
| `body.apply_impulse(impulse)` | Change velocity immediately |
| `body.speed()`, `body.momentum()`, `body.kinetic_energy()` | Inspect physical quantities |
| `world.contacts` | Body pairs in contact during the last fixed step |
| `world.dropped_time` | Time discarded because of the step limit |
| `EntityBinding(body, entity, scale, origin)` | Synchronize physical and graphical coordinates |

Use consistent units (preferably SI); world x points right and y points up. Rendering converts world coordinates to screen coordinates. The engine uses semi-implicit Euler integration. Use `tick()` for reproducible fixed-step experiments. Linear drag is expressed in kg/s when using SI units. World boundary contacts have no tangential friction; use a static box for a frictional floor.

### Numerical limitations

This is not a full rigid-body physics engine. Rotation, torque, continuous collision detection and a multi-contact solver are not implemented. Small fast bodies may tunnel through obstacles; stiff springs require sufficiently small time steps. Low-speed restitution is suppressed for stability. Pairwise forces and collision checks scale quadratically with body count. Prefer small scenes, especially in Skulpt. A restitution of zero equalizes normal contact velocity but does not permanently attach bodies.

## frameCraftSim — Simulation Framework

frameCraftSim interprets SimSpec definitions, builds physical worlds and graphical scenes, manages experiment parameters and actions, and records measurements. Authors can create new interactive learning content without writing a separate game loop for each experiment.

### Quick start — projectile lab

Save the following as `main.py` with the new modules available:

```python
import frameCraft as fc
from frameCraftSim import Simulation

spec = {
    'schemaVersion': '0.1',
    'title': 'Projectile Lab',
    'world': {'gravity': [0, -9.81], 'bounds': [0, 0, 50, 25]},
    'view': {'window': [800, 600], 'scale': 14, 'origin': [40, 490]},
    'parameters': {
        'angle': {'default': 45, 'min': 5, 'max': 85, 'step': 5, 'unit': 'deg'},
        'speed': {'default': 15, 'min': 5, 'max': 20, 'step': 1, 'unit': 'm/s'}
    },
    'objects': [
        {'id': 'ball', 'type': 'circle', 'radius': 0.4,
         'position': [2, 0.4], 'mass': 1, 'restitution': 0,
         'color': [70, 190, 250]},
        {'id': 'floor', 'type': 'box', 'size': [50, 0.4],
         'position': [25, -0.2], 'static': True, 'color': [100, 160, 100]}
    ],
    'actions': {
        'launch': [{'type': 'reset'}, {'type': 'setPolarVelocity',
                    'target': 'ball', 'angle': '$parameters.angle',
                    'speed': '$parameters.speed'}, {'type': 'resume'}],
        'up': [{'type': 'increase', 'parameter': 'angle'}],
        'down': [{'type': 'decrease', 'parameter': 'angle'}],
        'faster': [{'type': 'increase', 'parameter': 'speed'}],
        'slower': [{'type': 'decrease', 'parameter': 'speed'}],
        'pause': [{'type': 'toggle'}],
        'reset': [{'type': 'reset'}],
        'step': [{'type': 'step'}]
    },
    'controls': [
        {'label': 'Launch', 'action': 'launch', 'keys': ['space']},
        {'label': 'Angle +', 'action': 'up', 'keys': ['up']},
        {'label': 'Angle -', 'action': 'down', 'keys': ['down']},
        {'label': 'Speed +', 'action': 'faster', 'keys': ['right']},
        {'label': 'Speed -', 'action': 'slower', 'keys': ['left']},
        {'label': 'Pause', 'action': 'pause', 'keys': ['p']},
        {'label': 'Reset', 'action': 'reset', 'keys': ['r']},
        {'label': 'Step', 'action': 'step', 'keys': ['s']}
    ],
    'measurements': [
        {'id': 'height', 'source': 'ball.y', 'unit': 'm'},
        {'id': 'speed', 'source': 'ball.speed', 'unit': 'm/s'},
        {'id': 'energy', 'source': 'ball.kinetic_energy', 'unit': 'J'}
    ],
    'tasks': ['Compare the ranges for different launch angles.']
}

sim = Simulation(spec)
sim.install()
fc.START()
```

Use buttons or keyboard shortcuts. Launch resets the experiment, applies the selected initial velocity and resumes the simulation. Parameter changes are applied to model references when the world is rebuilt, or when an action resolves a parameter reference. The ball does not bounce, but can continue sliding; automatic first-impact range measurement is not implemented. The `tasks` field is metadata rather than automatically rendered instructions.

For hosted execution, call `sim.install()` and follow the existing host convention instead of starting another loop. The default scene name is `simulation`.

## SimSpec — Declarative Simulation Specification

SimSpec is a versioned, JSON-compatible domain-specific specification for interactive simulations. A Python dictionary is the primary entry point, so a filesystem or JSON parser is not required in the target runtime. Where Python's `json` module is available, `frameCraftSim.load_json(text)` can parse JSON text. No arbitrary expressions or inline code are evaluated.

### SimSpec 0.1 reference

| Field | Supported content |
| --- | --- |
| `schemaVersion` | Required string: `0.1` |
| `title` | Display title |
| `world` | `gravity`, `fixed_dt`, `max_steps`, `bounds`, `max_bodies` |
| `view` | `window`, `scale`, `origin`, `background`, `fps` |
| `parameters` | Mapping of IDs to `default`, `min`, `max`, optional `step`, `label`, `unit` |
| `objects` | List of `id`, `type` (`circle` / `box`), `position`, `velocity`, `mass`, `radius` / `size`, `static`, `restitution`, `friction`, `drag`, `gravity_scale`, `collision`, `color` |
| `forces` | List of `spring`, `pairGravity`, `constant` definitions |
| `actions` | Mapping of action IDs to operation lists |
| `controls` | List of `label`, `action`, optional `keys` |
| `measurements` | List of `id`, `source`, optional `unit` |
| `presets` | List of `id`, `parameters` mappings |
| `tasks` | Educational metadata |
| `paused` | Initial paused state (default `True`) |

Parameters are numeric. References use `$parameters.<id>` as a complete value or list element. IDs cannot contain dots or start with `$`. Colors are RGB lists with integer values from 0 to 255. Bounds use `[xmin, ymin, xmax, ymax]`; scale is pixels per world unit and origin is in screen pixels. Units are conventions, not automatically converted.

Supported force definitions:

```python
{'type': 'spring', 'a': 'anchor', 'b': 'ball',
 'stiffness': 10, 'rest_length': 2, 'damping': 0.2}
{'type': 'pairGravity', 'G': 1, 'softening': 0.1}
{'type': 'constant', 'target': 'ball', 'force': [1, 0]}
```

| Action type | Additional fields |
| --- | --- |
| `reset`, `pause`, `resume`, `toggle`, `step` | None |
| `increase`, `decrease` | `parameter` |
| `setVelocity`, `impulse` | `target`, `value` (vector) |
| `setPolarVelocity` | `target`, `speed`, `angle` (degrees) |

Operations run sequentially. Reset keeps selected parameter values, clears measurement history and rebuilds the world. Step pauses and advances exactly one fixed step. Use `sim.set_parameter(name, value)`, `sim.action(name)` and `sim.preset(name)` from Python.

### AI-assisted authoring and validation

`frameCraftSim.CATALOG` provides a machine-readable vocabulary of supported fields. `validate(spec)` checks the initial model, references and supported actions, raising an exception on errors. It is not a complete JSON Schema or a scientific correctness guarantee.

A suggested AI authoring prompt:

> Generate a valid SimSpec 0.1 definition as JSON using only the documented fields and component types. Ensure all body and parameter references exist. Use consistent SI units, a small object count, meaningful parameter ranges, and launch, pause and reset actions. Add measurement sources and educational research questions. Check the physical plausibility of the model.

The intended workflow is natural-language description → SimSpec generation → validation → simulation → classroom testing. Authors can edit the definition directly or extend the model with Python. Do not invent unsupported components or put executable code into SimSpec data. Generated content needs both technical and subject-matter review.

## More simulation examples

### Spring pendulum without graphics

```python
from frameCraftSim import Simulation
sim = Simulation({
    'schemaVersion': '0.1', 'title': 'Spring Pendulum', 'paused': False,
    'world': {'gravity': [0, -9.81]},
    'objects': [
        {'id': 'anchor', 'type': 'circle', 'position': [0, 8], 'static': True},
        {'id': 'mass', 'type': 'circle', 'position': [0, 5], 'mass': 1}
    ],
    'forces': [{'type': 'spring', 'a': 'anchor', 'b': 'mass',
                'stiffness': 20, 'rest_length': 2, 'damping': 0.2}],
    'measurements': [{'id': 'height', 'source': 'mass.y', 'unit': 'm'}]
})
for i in range(600):
    sim.single_step()
print(sim.measure())
```

For an orbital laboratory, use zero uniform gravity, `pairGravity`, and bodies with `collision=False`. Keep masses, velocities and the gravitational constant consistently scaled. For a collision laboratory, configure two circles with different initial velocities and restitution values.

## Measurements and CodeRoom DataLab

`sim.measure()` returns current measurements as a dictionary. Time is included automatically. Supported sources are `world.kinetic_energy` and body ID followed by one of `.x`, `.y`, `.vx`, `.vy`, `.ax`, `.ay`, `.mass`, `.speed`, `.kinetic_energy`, `.momentum_x`, `.momentum_y`. Acceleration describes force acceleration before contact impulses.

`sim.history` stores up to 600 samples by default (every six fixed steps and at reset). Assign a callback to `sim.on_sample` to forward measurements. In graphical mode, `ctx.vars['sim_values']` exposes current measurements. These are integration points for CodeRoom DataLab, not a completed DataLab API. Existing Python snapshot mechanisms can also capture variables populated from measurements.

Custom Python force functions can be registered directly with `World.add_force()`. If a force is not defined in SimSpec, register it again after `Simulation.reset()`.

## Examples

The repository contains complete game projects in the `examples/` directory:

```text
examples/
├── breakout/
├── flappy/
├── frogger/
└── space_invaders/
```

Run an example using standard Python and Pygame:

```bash
python examples/breakout/main.py
```

The simulation examples above are inline examples in this README; separate example directories are not assumed to exist.

## Educational focus

frameCraft does not aim to replace Pygame or hide Python behind a large engine. Learners can start with small games, explore ready-made experiments, modify declarative definitions and gradually implement their own algorithms and physical models.

Typical learning topics include variables, conditions, loops, functions, coordinates, movement, keyboard input, scenes, game states, entities, collision detection, UI, project structure, vectors, forces, numerical integration, energy, momentum, oscillations and experimental data analysis.

| Learning project | Concepts | Status |
| --- | --- | --- |
| Projectile lab / artillery game | Trigonometry, gravity, trajectories | Lab example included above |
| Billiards / collision lab | Momentum, restitution, friction | Basic physics available |
| Orbital lab / gravity golf | Gravitational attraction | Basic physics available |
| Spring pendulum | Oscillations, damping | Example included above |
| Galton board | Probability and distributions | Future content; additional geometry may be needed |
| Bridge builder / wave lab | Springs and constraints | Future content; additional solvers may be needed |

## Compatibility

frameCraft 1.x keeps the established import `import frameCraft as fc` to maintain compatibility with existing frameCraft and CodeRoom projects. The published package currently requires Python 3.9 or newer.

The new modules use classic Python classes, basic data structures and `math`, avoiding external physics dependencies and modern syntax requirements. They are designed for compatibility with the existing CodeRoom Skulpt and Pygame implementation. Both new modules must be made importable by the host in the same way as the established modules. Actual host execution and rendering still require verification.

## Development

```bash
git clone https://github.com/gab211/pygame-framecraft.git
cd pygame-framecraft
python -m pip install -e .
```

Place `frameCraftPhysics.py` and `frameCraftSim.py` alongside the existing files in `src/` if they have not yet been added. Ensure the packaging configuration includes all five modules:

```toml
[tool.setuptools]
package-dir = {"" = "src"}
py-modules = [
    "frameCraft",
    "frameCraftGFX",
    "frameCraftUI",
    "frameCraftPhysics",
    "frameCraftSim"
]
```

Update the existing section rather than adding a duplicate. Then install the repository in editable mode and run the examples.

### Validation and host acceptance

The initial extension smoke tests covered free fall, elastic circle collision, circle-box collision, spring force, step limiting, SimSpec actions and parameter binding, rejection of unknown object types and entity coordinate synchronization. The projectile example was exercised with test doubles for Core/GFX/UI. This was not a real rendering test.

Before releasing the extensions:

1. Verify both imports in CodeRoom/Skulpt.
2. Run the projectile lab and verify buttons, keys, pause, single step and reset.
3. Compare collision, spring and measurement results against reference models.
4. Check host stop/restart behavior and ensure there is no duplicate movement or game loop.
5. Measure performance with 20–50 bodies and set appropriate resource limits.

## Building the package

Install the Python build frontend and build the source distribution and wheel:

```bash
python -m pip install build
python -m build
```

Generated packages are written to `dist/`.

## Project structure

Target repository structure including the two new modules:

```text
pygame-framecraft/
├── .github/
│   └── workflows/
├── examples/
├── src/
│   ├── frameCraft.py
│   ├── frameCraftGFX.py
│   ├── frameCraftUI.py
│   ├── frameCraftPhysics.py
│   └── frameCraftSim.py
├── CHANGELOG.md
├── CONTRIBUTING.md
├── LICENSE
├── README.md
├── pyproject.toml
└── .gitignore
```

## Roadmap

Planned extensions include a complete JSON Schema, extensible component registration, sliders and selection controls, mouse tools, trails and vector overlays, charts, localization, automatic parameter studies, customizable events and additional simulation models such as agents and cellular automata. Direct DataLab integration, advanced constraints and rotational physics are future work. These are not features of SimSpec 0.1.

## Versioning

frameCraft uses semantic versioning: `MAJOR.MINOR.PATCH` (for example `1.0.0`, `1.1.0`, `1.1.1`, `2.0.0`). Breaking compatibility changes are reserved for major versions of the stable package.

SimSpec has its own specification version, independent of the package version. The current experimental version is `0.1`; its format may evolve before stabilization.

## Contributing

Bug reports, improvements and contributions are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md) for contribution guidelines.

## License

frameCraft is released under the MIT License. See [LICENSE](LICENSE) for details.

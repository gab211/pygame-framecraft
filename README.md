# frameCraft – Build. Simulate. Explore.

frameCraft is an independent open-source Python framework for educational 2D games, physics and interactive experiments. It builds on Pygame for presentation while its physics and simulation modules can also run headlessly.

## The modules

| Module | Purpose |
| --- | --- |
| `frameCraft` | Game configuration, scenes, entities, input, rules and runtime |
| `frameCraftGFX` | Entity graphics, drawing primitives and visual particle effects |
| `frameCraftUI` | Anchored text overlays and context-bound display |
| `frameCraftPhysics` | Independent 2D rigid-body physics, contacts, sensors and raycasts |
| `frameCraftSim` | SimSpec 0.1 experiments, controls, measurements, randomness and statistics |
| `frameCraftAgent` | Optional bounded agent environments, reproducible runs, decision traces and strategy comparisons |
| `frameCraftPresentation` | Classic and interactive presentation slides |

## Documentation

Start at the [documentation index](docs/index.md). It links the [getting-started guide](docs/getting-started.md), [architecture](docs/architecture.md), full [API reference](docs/api/core.md), [SimSpec reference](docs/simspec/overview.md), practical [guides](docs/guides/game-development.md), [AI Engine Contract](docs/ai/engine-contract.md) and [AI Generation Guidelines](docs/ai/generation-guidelines.md), and [runtime integration notes](docs/integration/coderoom.md).

## Installation and quick start

Install the published distribution with:

```bash
pip install pygame-framecraft
```

To update:

```bash
pip install --upgrade pygame-framecraft
```

In a checkout, install the package with `python -m pip install -e .`. Pygame is a dependency for Core/GFX/UI; Physics and Sim can be used headlessly.

```python
import frameCraft as fc

fc.GAME("My game", window=(640, 400), fps=60)
fc.SCENE("main")

@fc.SCENE_BUILD("main")
def build(ctx):
    fc.ENTITY("player", (320, 200), tag="player")
    fc.RECT("player", 40, 40)

fc.START()
```

See [Getting started](docs/getting-started.md) for a complete walkthrough. The optional `frameCraftAgent` module adds renderer-free, locally controlled AI experiments; see the [Agent API](docs/api/agent.md).

## Examples and tests

Legacy: [Breakout](examples/breakout/README.md), [Flappy](examples/flappy/README.md), [Frogger](examples/frogger/README.md), and [Space Invaders](examples/space_invaders/README.md).

New: [Physics Playground](examples/physics_playground/README.md), [Collision Lab](examples/collision_lab/README.md), [Effects Showcase](examples/effects_showcase/README.md), [Pachinko](examples/pachinko/README.md), [Robot Sensors](examples/robot_sensors/README.md), [Traffic Lab](examples/traffic_lab/README.md), [Smart Home AI Lab](examples/smart_home_ai_lab/README.md), [Traffic AI Lab](examples/traffic_ai_lab/README.md), [Braking Lab](examples/braking_lab/README.md), and [Casino Lab](examples/casino_lab/README.md).

## Runtime notes

Regular Python with Pygame is the locally supported development path. Integration of the extended engine with CodeRoom has been manually confirmed; this does not establish compatibility of every desktop API or every example under Skulpt. Host-driven Core execution exposes `FC_BOOT`, `FC_STEP` and `FC_DRAW`. See [CodeRoom integration](docs/integration/coderoom.md).

frameCraft is independent of and not affiliated with the Pygame project. See [CONTRIBUTING.md](CONTRIBUTING.md) and [LICENSE](LICENSE).


## Development setup (Windows PowerShell)

Requires [uv](https://docs.astral.sh/uv/). Open PowerShell in the repository root (`pygame-framecraft/`) and execute the entire block.

```powershell
if (Get-Command deactivate -ErrorAction SilentlyContinue) { deactivate }

if (Test-Path .venv) {
    Rename-Item .venv ".venv_backup_$(Get-Date -Format yyyyMMddHHmmss)"
}

uv venv --python 3.12 --seed .venv
if ($LASTEXITCODE) { throw "venv creation failed" }

uv pip install --python .\.venv\Scripts\python.exe -e . build pytest
if ($LASTEXITCODE) { throw "Installation failed" }

Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.\.venv\Scripts\Activate.ps1

python --version
python -c "import pygame, frameCraft; print(frameCraft.__file__)"
if ($LASTEXITCODE) { throw "Import failed" }

Set-Location .\examples\pachinko
python main.py
```

This creates a Python 3.12 environment, installs the development dependencies, verifies the installation and launches the Pachinko example. Existing `.venv` directories are backed up automatically.

The editable installation ensures that changes to `src/` are immediately available without rebuilding.

### Activate the environment

```powershell
.\.venv\Scripts\Activate.ps1
```

### Run an example

From the repository root with `.venv` activated:

```powershell
cd .\examples\casino_lab
python main.py
```

### Build the package

From the repository root:

```powershell
python -m build
```

### Run automated tests

From the repository root:

```powershell
python -m pytest
```

## Interactive Presentations

frameCraft 1.4 adds interactive presentations alongside games, simulations and AI labs: combine classic slides with live experiments using Python or declarative JSON. Native layouts include titles, content, two columns, tables, bar charts and simulation scenes; image slides are not implemented. Dark/light themes, adaptive font sizing, wrapping and scrollable long text help keep slides readable. Navigate with PageDown/PageUp; scroll overflowing content with the mouse wheel or Up/Down.

```python
from frameCraftPresentation import Presentation, Slide

Presentation(title="My presentation", slides=[
    Slide("intro", "title", "Ideas in motion", subtitle="PageDown to continue"),
    Slide("summary", "content", "Explore", bullets=["Explain", "Experiment"]),
]).start()
```

Run with CPython/Pygame or in a compatible CodeRoom Studio Skulpt/Pygame environment. Host filesystem and Pygame support may differ. See the [Presentation API](docs/api/presentation.md) for JSON, simulation adapters and limitations, and the [examples](examples/presentation_json/main.py).

# Contributing

## Source of truth

The GitHub repository is the development source of truth for frameCraft.

The copies shipped with CodeRoom are generated from released versions and should not be edited independently.

## Runtime source files

The runtime consists of five modules:

```text
src/frameCraft.py
src/frameCraftGFX.py
src/frameCraftUI.py
src/frameCraftPhysics.py
src/frameCraftSim.py
```

See [the documentation index](docs/index.md) for module responsibilities, public APIs and SimSpec details. Physics and Sim are independent of Pygame; Core, GFX and UI use the Pygame-compatible rendering runtime.

Keep changes compatible with both:

- CodeRoom pygame-light hosted mode
- standard CPython + pygame standalone mode

## Compatibility rules

Do not introduce CodeRoom-specific imports into the shared runtime.

The hosted API must remain compatible:

```text
FC_BOOT(...)
FC_STEP(events, dt)
FC_DRAW(screen)
```

Existing educational code using:

```python
import frameCraft as fc
```

should remain compatible unless a future major version explicitly changes the API.

## Regression tests

Install the local package with its test dependencies, then run the suite from the repository root:

```bash
python -m pip install -e ".[test]"
python -m pytest
```

In VS Code, run **Tasks: Run Task** and select **Run frameCraft regression tests**. Add deterministic tests for existing public behavior, with tolerances appropriate to numerical calculations; avoid changing engine behavior to satisfy a test. These automated CPython tests do not replace manual acceptance in the CodeRoom/Skulpt host, which must be checked separately.

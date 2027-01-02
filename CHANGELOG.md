# Changelog

All notable changes to frameCraft will be documented in this file.

The project follows semantic versioning.

## [Unreleased]

## [1.4.0] - Interactive Presentations

### Added

- Presentation API with Python and declarative JSON decks, native title, content, two-column, table, bar-chart and interactive simulation slides.
- Dark and light themes, configurable typography, adaptive text wrapping and font sizing, scrolling for long text, and layout and font caching.
- Slide navigation, simulation adapter lifecycle with fresh instances on re-entry, and Core shutdown handling.
- Presentation examples, API documentation and guidance for AI coding agents.

### Compatibility and limitations

- Supports CPython/Pygame and compatible CodeRoom Studio Skulpt/Pygame hosts; host filesystem, fonts and Pygame support can differ. CodeRoom host features are not part of the standalone library.
- Initial layout of text-heavy slides can still be comparatively slow under Skulpt. Tables and charts do not scroll; images and CSV import are not implemented.

## [1.3.0] - 2026-12-29

### Added

- Optional `frameCraftAgent` module with `AgentEnvironment` for explicitly selected scalar observations and metrics and an allowlist of declared actions.
- Controlled single/multiple simulation ticks, bounded fast-forward, seeded resets, reproducible run metadata, goal/failure/timeout/stopped states and optional numeric scoring.
- Metric metadata and bounded decision traces with optional reasons, before/after observations and measurements.
- `AgentComparison` for sequential strategy comparisons with shared seeds, starting parameters and tick budgets, plus copied results and numeric summaries.
- Smart Home AI Lab for reproducible energy/comfort comparisons and Traffic AI Lab for seeded fixed-versus-adaptive signal strategies.
- Agent API documentation, AI recipes for smart-home experiments and traffic agents, and updated machine-readable AI routing/catalogs.

### Fixed

- Corrected `ExperimentSeries._prepare_trial()` to set the experiment-reset marker on the simulation while resetting each trial, allowing repeated seeded trials to complete and restoring the original seed afterward.

### Compatibility

- Agent and simulation model APIs are renderer-free; visual execution still requires a compatible Pygame host. CodeRoom Studio/Skulpt and external WebMCP integration have not been verified by this release preparation.
- `frameCraftAgent` is optional and does not replace `ExperimentSeries`; use the latter for parameterized simulation trials and `AgentComparison` for callable controller policies.

## [1.2.0] - 2026-12-24

### Added

- Responsive UI layouts and viewports, style states, themes, and screen-space dashboard components and charts.
- Parameter bindings and configuration synchronization for interactive simulations.
- Procedural graphics, backgrounds, particles and trails, plus camera, coordinate transformation and animation support.
- Scheduling, timed sequences, scene management and screen transitions.
- Tilemaps, tilesets, tile collision and platformer support, navigation and pathfinding, and entity movement behaviors and lifecycle handling.
- Measurement history, telemetry, charts, automated experiments and parameter sweeps.
- Procedural audio, sound presets and sound sequences, with host-dependent audio capabilities treated as optional.
- Expanded API documentation and AI generation guidelines for the implemented engine features and compatibility boundaries.

### Changed

- Extended frameCraft from the 1.1.0 physics and simulation release into a broader interactive game and STEM simulation framework.

### Fixed

- Corrected virtual-button rendering for the affected rendering cases.
- Corrected simulation sweep validation and parameter handling.

### Compatibility

- No blanket browser or Skulpt compatibility is claimed for the new features; support depends on the host and has not been practically confirmed for every feature.

## [1.1.0] - 2026-12-16

### Added

- `frameCraftPhysics`, an independent educational 2D physics engine, and `frameCraftSim`, a simulation framework.
- SimSpec 0.1, a declarative simulation specification (schema version remains 0.1).
- Circles, rotated boxes and convex polygons; forces, impulses, friction, restitution and rotational dynamics.
- Collision contact information and lifecycle events, sensors and raycasting, springs, and softened pair gravity.
- Declarative simulation parameters, actions, events, controls, measurements and presets; seeded random experiments and statistics.
- GFX particle effects and emitters.
- Eight reference examples: Physics Playground, Collision Lab, Effects Showcase, Pachinko, Robot Sensors, Traffic Lab, Braking Lab and Casino Lab.
- Comprehensive API, SimSpec and integration documentation, plus the AI Engine Contract and Generation Guidelines.
- Regression test infrastructure and a GitHub test workflow.

### Changed

- Expanded the framework scope from educational games to interactive STEM simulations.
- Updated the README, documentation structure and package configuration; improved CodeRoom integration.

### Fixed

- Corrected rotational effective-mass calculations, representative contact points, collision lever arms and friction calculations.
- Prevented effect-action dispatch when no effect handler is installed.
- Removed unsupported `Entity.angle` assignments from simulation bindings.
- Corrected rotated box and polygon rendering in SimSpec simulations.

### Compatibility

- CodeRoom integration of the extended engine was manually confirmed. This does not claim complete compatibility with every desktop API or every example under Skulpt.

## [0.1.0] - Unreleased

### Added

- Initial public project structure.
- Shared runtime concept for CodeRoom pygame-light and standard pygame.
- Standalone start support.
- GitHub/PyPI packaging structure.

# Changelog

All notable changes to frameCraft will be documented in this file.

The project follows semantic versioning.

## [Unreleased]

### Added

- `frameCraftPhysics`: lightweight 2D physics engine written in pure Python, with dynamic and static bodies, fixed time steps, forces, impulses, collision response, friction, restitution, springs, damping, and gravitational interactions.
- `frameCraftSim`: declarative simulation framework with parameter bindings, actions, simulation controls, presets, and measurement recording.
- SimSpec 0.1 (Declarative Simulation Specification): a versioned, JSON-compatible format for describing interactive simulations, including basic validation and a machine-readable field catalog.
- Integration interfaces for connecting physics bodies and simulations to existing frameCraft scenes, entities, graphics, and UI.
- Documentation and examples for physics-based games, scientific simulations, and AI-assisted creation of educational content.

### Changed

- Expanded the educational scope from 2D game development to interactive experiments and scientific simulations.
- Updated the README to introduce the five-module frameCraft architecture and the tagline "Build. Simulate. Explore."

### Compatibility

- The new modules are designed to preserve the established frameCraft API and existing game projects.
- No external physics libraries or native physics extensions are required.
- The new modules target standard CPython and the CodeRoom Skulpt/pygame-compatible runtime. Runtime verification in CodeRoom remains pending.

## [0.1.0] - Unreleased

### Added

- Initial public project structure.
- Shared runtime concept for CodeRoom pygame-light and standard pygame.
- Standalone start support.
- GitHub/PyPI packaging structure.

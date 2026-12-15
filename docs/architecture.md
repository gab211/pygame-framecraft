# Architecture and lifecycle

`frameCraft` owns GAME configuration, scene registry, the current context, entities and input/update/render orchestration. A scene build callback constructs its entities and registrations. A frame advances through `FC_STEP(events, dt)`; drawing is separate through `FC_DRAW(screen)`. `START()` delegates to the standalone Pygame loop. Host mode must not start another loop.

GFX stores drawing descriptions in an entity's `data['gfx']` and renders them during Core drawing; its particles are separate visual-only state. UI keeps a module-level text registry and draws overlays. Physics is a pure-Python 2D world with its own fixed-step accumulator and SI-recommended world units. Sim constructs a Physics world from a validated dictionary and can install a view/control scene into Core. Physics and Sim do not require Pygame unless the Core integration path is used.

Core collision is lightweight entity/rectangle behavior, not a rigid-body solver. Physics offers shape contacts, impulses, sensors and raycasts and has separate units, stepping, event state and limitations. See [Core](api/core.md), [Physics](api/physics.md), and [Sim](api/sim.md).
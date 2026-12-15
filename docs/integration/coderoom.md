# CodeRoom integration

Core source documents the host-managed contract: host invokes `FC_BOOT(scene)`, `FC_STEP(events, dt)` and `FC_DRAW(screen)`. This repository does not contain CodeRoom; its exact package-loading and Pygame behavior cannot be independently verified here. Do not start `START()` when the host owns the loop.

For regular CPython, install the package and use Pygame; `START()` owns initialization and the loop. `frameCraftPhysics` and headless `frameCraftSim` need no Pygame. Sim's installed graphical view relies on Core/GFX/UI. CodeRoom runtime compatibility for newer Physics/Sim features must be practically tested; no blanket compatibility guarantee is made.
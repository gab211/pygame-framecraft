# Skulpt compatibility

Core contains compatibility-minded code and documents host entry points, but source-level intent is not proof that every operation works under a specific Skulpt/Pygame implementation. Physics and Sim use Python constructs and math operations that are independent of Pygame, yet their actual Skulpt execution, performance, JSON availability, random behavior, graphical installation and event wiring still require practical testing in CodeRoom.

The reliable distinction is architectural: Physics/headless Sim do not import Pygame; Core/GFX/UI and Sim's Core installation require compatible rendering APIs. Consult [CodeRoom integration](coderoom.md). Avoid treating CPython regression tests as host acceptance tests.
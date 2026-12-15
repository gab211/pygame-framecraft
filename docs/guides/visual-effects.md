# Visual effects

Use the built-in profiles or register a custom profile. Effects are visual-only and screen-positioned.

```python
import frameCraftGFX as gfx
gfx.effect("sparks", (200, 150), intensity=1.5, direction=90)
gfx.register_effect("glow", {"count": 16, "speed": 20, "life": 0.6,
                              "size": 3, "grow": 4, "colors": [(80, 180, 255)]})
gfx.effect("glow", (200, 150))
```

For continuous emission use `emitter(...)`, update it each frame and stop the returned source when appropriate. See [GFX API](../api/gfx.md) for limits and no-fade constraint.
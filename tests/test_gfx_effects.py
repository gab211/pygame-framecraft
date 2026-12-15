import frameCraftGFX as gfx


def setup_function():
    gfx.reset_effects()


def test_particle_lifecycle_update_expiration_and_reset():
    gfx.register_effect("test_life", {"count": 2, "speed": 10, "life": 1, "size": 2, "gravity": 0, "colors": [(1, 2, 3)]})
    assert gfx.effect("test_life", (4, 5)) == 2
    before = gfx._PARTICLES[0]["x"]
    gfx.update_effects(.25, 1)
    assert gfx._PARTICLES[0]["x"] != before
    gfx.update_effects(.8, 2)
    assert not gfx._PARTICLES
    gfx.effect("test_life")
    gfx.reset_effects()
    assert not gfx._PARTICLES and not gfx._EMITTERS


def test_profiles_emitters_position_stop_and_particle_limit():
    for name in ("explosion", "fire", "smoke", "sparks", "electric", "dust", "debris", "shockwave", "confetti"):
        gfx.effect(name, (10, 20))
    assert len(gfx._PARTICLES) <= gfx.MAX_PARTICLES
    gfx.reset_effects()
    source = gfx.emitter("smoke", (1, 2), rate=10)
    source.set_position((7, 8))
    original_particle = gfx._particle
    gfx._particle = lambda profile, position, size, duration, direction, colors: gfx._PARTICLES.append({"x":position[0],"y":position[1],"vx":0,"vy":0,"life":1,"maxlife":1,"size":2,"grow":0,"gravity":0,"drag":0,"color":(1,1,1),"shape":"circle","angle":0})
    gfx.update_effects(.3, 10)
    assert gfx._PARTICLES
    assert (gfx._PARTICLES[0]["x"], gfx._PARTICLES[0]["y"]) == (7, 8)
    gfx._particle = original_particle
    source.stop()
    count = len(gfx._PARTICLES)
    gfx.update_effects(.2, 11)
    assert len(gfx._PARTICLES) <= count
    gfx.reset_effects()
    gfx.register_effect("many", {"count": 700, "life": 2, "colors": [(0, 0, 0)]})
    assert gfx.effect("many") == gfx.MAX_PARTICLES
    assert len(gfx._PARTICLES) == gfx.MAX_PARTICLES
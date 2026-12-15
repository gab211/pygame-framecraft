"""SimSpec-driven endless pachinko machine with a small sensor recycle controller."""
import json
import os

import frameCraft as fc
import frameCraftGFX as gfx
import frameCraftUI as ui
import frameCraftPhysics as ph
import frameCraftSim as sim

HERE = os.path.dirname(os.path.abspath(__file__))
SCALE, ORIGIN = 35, (270, 435)
MARBLES = ["marble_%02d" % i for i in range(18)]


def main():
    with open(os.path.join(HERE, "sandbox.json"), "r") as source:
        spec = json.load(source)
    assert sim.validate(spec)
    model = sim.Simulation(spec)
    model.set_effect_handler(lambda name, position, **options: gfx.effect(name, position, **options))
    view = spec["view"]
    fc.GAME(spec["title"], window=tuple(view["window"]), fps=view["fps"], background=tuple(view["background"]))
    fc.SCENE("pachinko")

    @fc.SCENE_BUILD("pachinko")
    def build(ctx):
        model.reset()
        ctx.vars["bindings"] = {}
        ctx.vars["ages"] = dict((name, 0.0) for name in MARBLES)
        ctx.vars["recycled"] = set()
        for body in model.world.bodies:
            entity = fc.ENTITY("body_" + body.name)
            fc.RECT(entity.name, max(2, int(body.width * SCALE)), max(2, int(body.height * SCALE)))
            entity.data["physics"] = body
            entity.data["color"] = model.colors[body.name]
            ctx.vars["bindings"][body.name] = entity
        for index, control in enumerate(spec["controls"]):
            fc.BIND("control_" + str(index), control["keys"])
            fc.VBUTTON("pachinko_button_" + str(index), "control_" + str(index),
                       (10 + index * 260, 720, 250, 30), control["label"])

        def update(frame):
            v = frame.vars
            for index, control in enumerate(spec["controls"]):
                if frame.pressed("control_" + str(index)):
                    model.action(control["action"])
                    if control["action"] == "reset":
                        v["ages"] = dict((name, 0.0) for name in MARBLES)
                        v["recycled"] = set()
            if not model.paused:
                for name in MARBLES: v["ages"][name] += frame.dt
            previous_time = model.world.time
            model.update(min(frame.dt, .05))
            stepped = model.world.time > previous_time
            if stepped and not model.paused:
                # Sensor events are per-update queues; process only after real fixed steps.
                for event in model.sensor_events():
                    if event["type"] != "begin": continue
                    info = event["sensor"]
                    marble = info.body_b.name if info.body_a.name == "exit_sensor" else info.body_a.name
                    if marble not in MARBLES or marble in v["recycled"]: continue
                    v["recycled"].add(marble)
                    body = model.world.by_name[marble]
                    # The SimSpec sensor event increments the run variable declaratively.
                    gfx.effect("shockwave", (270, 668), intensity=.6, size=.7, duration=.7)
                    x = model.random_float(-3.65, 3.65)
                    y = 7.45 + model.random_float(-.28, .38)
                    body.set_position((x, y))
                    body.set_velocity((model.random_float(-.75, .75), model.random_float(-.25, .1)))
                    v["ages"][marble] = 0.0
                # The event queue clears on subsequent updates; the just-teleported
                # marble is outside the sensor, so it can safely be armed again.
                v["recycled"].clear()
                # Recover stalled/off-course balls without rewarding a non-scoring reset.
                for name in MARBLES:
                    body = model.world.by_name[name]
                    if v["ages"][name] > 18 or body.y < -6.75 or abs(body.x) > 4.2:
                        body.set_position((model.random_float(-3.6, 3.6), 7.5))
                        body.set_velocity((model.random_float(-.6, .6), -.3))
                        v["ages"][name] = 0.0
            # Geometry is rebuilt in local pixel coordinates for rotated bodies.
            for body in model.world.bodies:
                entity = v["bindings"][body.name]
                entity.x = ORIGIN[0] + body.x * SCALE
                entity.y = ORIGIN[1] - body.y * SCALE
                if body.shape == "circle":
                    radius = max(2, int(body.radius * SCALE))
                    gfx.set_gfx(entity, [gfx.P_CIRCLE(0, 0, radius, fill=entity.data["color"], outline=(235, 243, 255), width=1)])
                else:
                    pts = [((x-body.x)*SCALE, -(y-body.y)*SCALE) for x, y in ph.world_vertices(body)]
                    gfx.set_gfx(entity, [gfx.P_POLY(pts, fill=entity.data["color"], outline=(126, 151, 185), width=1)])
            ui.UI_TEXT("pachinko_heading", 18, 12, "ENDLESS MARBLE MACHINE", size=24, color=(65, 220, 220))
            ui.UI_TEXT("pachinko_info", 18, 46, "RUNS %04d   |   %s   |   %d MARBLES" % (model.vars["runs"], "PAUSED" if model.paused else "RUNNING", len(MARBLES)), size=17, color=(239, 244, 251))
            ui.UI_TEXT("pachinko_hint", 18, 75, "18 reusable bodies | sensor-triggered recycling | no body spawning", size=13, color=(145, 163, 187))
        fc.RULE(update)

    fc.START_STANDALONE("pachinko")


if __name__ == "__main__":
    main()
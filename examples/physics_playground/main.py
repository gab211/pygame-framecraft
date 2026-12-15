"""Load and install the declarative Physics Playground SimSpec."""
import json
import os

import frameCraftSim as sim


HERE = os.path.dirname(os.path.abspath(__file__))


class BodyBinding(object):
    """Synchronize public Core pixel coordinates without unsupported Entity.angle."""
    def __init__(self, body, entity, scale, origin):
        self.body, self.entity = body, entity
        self.scale, self.origin = scale, origin
        self.sync()

    def sync(self):
        self.entity.x = self.origin[0] + self.body.x * self.scale
        self.entity.y = self.origin[1] - self.body.y * self.scale


def main():
    with open(os.path.join(HERE, "sandbox.json"), "r") as source:
        specification = json.load(source)
    simulation = sim.Simulation(specification)
    # SimSpec parameter bindings are staged; start with the configured magnitude.
    simulation.world.gravity = (0, -simulation.parameters["gravity"])

    # The current Sim installer assigns Entity.angle, which is not part of Core's
    # slotted public Entity model. Install the same scene using public bindings and
    # represent every rotated rectangle as an already-rotated GFX polygon.
    import frameCraft as fc
    import frameCraftGFX as gfx
    import frameCraftUI as ui
    import frameCraftPhysics as ph

    view = specification["view"]
    width, height = view["window"]
    scale = view["scale"]
    origin = view["origin"]
    scene = "physics_playground"
    fc.GAME(specification["title"], window=(width, height), fps=view["fps"], background=tuple(view["background"]))
    fc.SCENE(scene)

    @fc.SCENE_BUILD(scene)
    def build(ctx):
        simulation.reset()
        simulation.world.gravity = (0, -simulation.parameters["gravity"])
        simulation.bindings = []
        for body in simulation.world.bodies:
            entity = fc.ENTITY("sim_" + body.name)
            fc.RECT(entity.name, max(1, int(body.width * scale)), max(1, int(body.height * scale)))
            color = simulation.colors[body.name]
            if body.shape == "circle":
                parts = [gfx.P_CIRCLE(0, 0, max(1, int(body.radius * scale)), fill=color)]
            elif body.shape == "polygon" or body.angle != 0:
                points = [((x - body.x) * scale, -(y - body.y) * scale) for x, y in ph.world_vertices(body)]
                parts = [gfx.P_POLY(points, fill=color)]
            else:
                parts = [gfx.P_RECT(-body.width * scale / 2, -body.height * scale / 2,
                                    body.width * scale, body.height * scale, fill=color)]
            gfx.set_gfx(entity, parts)
            simulation.bindings.append(BodyBinding(body, entity, scale, tuple(origin)))

        controls = specification.get("controls", [])
        for index, control in enumerate(controls):
            key = "sim_control_" + str(index)
            fc.BIND(key, control.get("keys", []))
            fc.VBUTTON(key, key, (8 + index * 196, height - 38, 188, 32), control["label"])
        ui.UI_TEXT("playground_status", 16, 10, bind="playground_status", size=18)
        ui.UI_TEXT("playground_gravity", 16, 34, bind="playground_gravity", size=16)

        def update(frame):
            for index, control in enumerate(controls):
                if frame.pressed("sim_control_" + str(index)):
                    simulation.action(control["action"])
            simulation.update(frame.dt)
            for binding in simulation.bindings:
                binding.sync()
                body = binding.body
                if body.shape == "polygon" or body.shape == "box":
                    vertices = ph.world_vertices(body)
                    points = [((x - body.x) * scale, -(y - body.y) * scale) for x, y in vertices]
                    gfx.set_gfx(binding.entity, [gfx.P_POLY(points, fill=simulation.colors[body.name])])
            frame.vars["playground_status"] = ("PAUSED" if simulation.paused else "RUNNING") + " | t=%.2f s" % simulation.world.time
            frame.vars["playground_gravity"] = "Gravity: %.1f m/s² | moving bodies: %d" % (
                simulation.parameters["gravity"], sum(not body.static for body in simulation.world.bodies))
        fc.RULE(update)

    fc.START_STANDALONE("physics_playground")


if __name__ == "__main__":
    main()
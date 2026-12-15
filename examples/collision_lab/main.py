"""Interactive collision experiments using frameCraft's managed scene loop."""
import math

import pygame
import frameCraft as fc
import frameCraftGFX as gfx
import frameCraftUI as ui
import frameCraftPhysics as ph


W, H = 800, 600
BG = (13, 19, 32)
INK = (224, 233, 247)
MUTED = (137, 155, 181)
CYAN = (58, 218, 210)
ORANGE = (255, 170, 83)
PINK = (255, 112, 151)
NAMES = ["Circle vs circle", "Circle vs rectangle", "Off-center impact"]


def fresh_world(which):
    world = ph.World(gravity=(0, 0), fixed_dt=1.0 / 120, max_steps=8)
    if which == 0:
        world.add("A", ph.Circle(position=(-4, 0), velocity=(4.5, 0), radius=0.65, mass=1.2, restitution=0.82, friction=0.25))
        world.add("B", ph.Circle(position=(1.0, 0), velocity=(-0.4, 0), radius=0.85, mass=2.0, restitution=0.82, friction=0.25))
    elif which == 1:
        world.add("A", ph.Circle(position=(-4, 0.12), velocity=(5.0, 0), radius=0.62, mass=1.0, restitution=0.72, friction=0.35))
        world.add("B", ph.Box(position=(1.0, 0), size=(1.7, 1.6), mass=2.2, angle=12, fixed_rotation=True, restitution=0.72, friction=0.35))
    else:
        world.add("A", ph.Circle(position=(-4, 0.48), velocity=(5.3, 0), radius=0.48, mass=0.9, restitution=0.48, friction=0.5))
        world.add("B", ph.Box(position=(1.0, 0), size=(2.0, 1.4), mass=2.4, angle=0, fixed_rotation=False, angular_damping=0.08, restitution=0.48, friction=0.5))
    return world


def main():
    fc.GAME("frameCraft | Collision Lab", window=(W, H), fps=60, background=BG)
    fc.SCENE("collision_lab")

    @fc.SCENE_BUILD("collision_lab")
    def build(ctx):
        ctx.vars["which"] = 0
        ctx.vars["paused"] = False
        ctx.vars["world"] = fresh_world(0)
        ctx.vars["last"] = None
        ctx.vars["draw_entities"] = []
        fc.BIND("left", ["left", "a"])
        fc.BIND("right", ["right", "d"])
        fc.BIND("run", ["space"])
        fc.BIND("reset", ["r"])

        # Core/GFX draw registered entities; recreate them whenever an experiment changes.
        def make_draw_entities():
            ui.UI_RESET()
            ctx.vars["draw_entities"] = []
            for index in range(2):
                fc.ENTITY("lab_body_" + str(index), (400, 337))
            for index, body in enumerate(ctx.vars["world"].bodies):
                entity = ctx.E("lab_body_" + str(index))
                entity.alive = True
                fc.RECT(entity.name, max(1, int(body.width * 48)), max(1, int(body.height * 48)))
                entity.data["lab_body"] = body
                entity.data["lab_color"] = CYAN if index == 0 else ORANGE
                ctx.vars["draw_entities"].append(entity)
            # A Core rule keeps pixel-space entities synchronized to physics bodies.
            def sync(frame):
                for entity in frame.vars["draw_entities"]:
                    body = entity.data["lab_body"]
                    entity.x, entity.y = 400 + body.x * 48, 337 - body.y * 48
                    if body.shape == "circle":
                        gfx.set_gfx(entity, [gfx.P_CIRCLE(0, 0, int(body.radius * 48), fill=entity.data["lab_color"], outline=(245,249,255), width=2)])
                    else:
                        pts = [((x-body.x)*48, -(y-body.y)*48) for x,y in ph.world_vertices(body)]
                        gfx.set_gfx(entity, [gfx.P_POLY(pts, fill=entity.data["lab_color"], outline=(245,249,255), width=2)])
                contact = frame.vars.get("last")
                if contact is not None:
                    px, py = 400 + contact.point[0]*48, 337 - contact.point[1]*48
                    ui.UI_TEXT("lab_contact", px, py, "*", size=24, color=PINK)
                    ui.UI_TEXT("lab_normal", px + contact.normal[0]*38, py - contact.normal[1]*38, ">", size=20, color=PINK)
                ui.UI_TEXT("lab_title", 24, 18, "COLLISION LAB  |  " + NAMES[frame.vars["which"]], size=27, color=CYAN)
                ui.UI_TEXT("lab_controls", 24, 52, "LEFT / RIGHT scenario     SPACE pause     R reset", size=18, color=MUTED)
                ui.UI_TEXT("lab_state", 24, 82, "PAUSED" if frame.vars["paused"] else "RUNNING", size=18, color=ORANGE if frame.vars["paused"] else CYAN)
                if contact is not None:
                    ui.UI_TEXT("lab_contact_info", 24, 500, "Contact (%+.2f, %+.2f)  |  normal (%+.2f, %+.2f)" % (contact.point[0], contact.point[1], contact.normal[0], contact.normal[1]), size=18, color=INK)
                    ui.UI_TEXT("lab_impulse", 24, 528, "Approach %.2f m/s    Normal impulse %.2f N*s" % (contact.approach_speed, contact.normal_impulse), size=18, color=INK)
                else:
                    ui.UI_TEXT("lab_contact_info", 24, 510, "Waiting for impact - velocity arrows show initial motion.", size=18, color=MUTED)
            fc.RULE(sync)

        make_draw_entities()

        def update(frame):
            if frame.pressed("left"):
                frame.vars["which"] = (frame.vars["which"] - 1) % len(NAMES)
                frame.vars["world"] = fresh_world(frame.vars["which"])
                frame.vars["last"] = None
                make_draw_entities()
            if frame.pressed("right"):
                frame.vars["which"] = (frame.vars["which"] + 1) % len(NAMES)
                frame.vars["world"] = fresh_world(frame.vars["which"])
                frame.vars["last"] = None
                make_draw_entities()
            if frame.pressed("run"):
                frame.vars["paused"] = not frame.vars["paused"]
            if frame.pressed("reset"):
                frame.vars["world"] = fresh_world(frame.vars["which"])
                frame.vars["last"] = None
                frame.vars["paused"] = False
                make_draw_entities()
            world = frame.vars["world"]
            if not frame.vars["paused"]:
                world.step(min(frame.dt, 0.05))
                for event in world.events:
                    if event["type"] in ("begin", "stay"):
                        frame.vars["last"] = event["contact"]
        fc.RULE(update)

    fc.START_STANDALONE("collision_lab")


if __name__ == "__main__":
    main()
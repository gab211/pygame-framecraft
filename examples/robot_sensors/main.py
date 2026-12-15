"""Top-down robot with three public Physics raycast sensors."""
import math
import pygame
import frameCraft as fc
import frameCraftGFX as gfx
import frameCraftUI as ui
import frameCraftPhysics as ph

W, H = 900, 620
ORIGIN = (450, 365)
SCALE = 38
MAX_RANGE = 6.0
WALLS = [(-7, 4, 4, .45), (-4, -1, .45, 5), (1, 4, 5, .45), (6, -2, .45, 5), (-1, -5, 5, .45), (-7, -4, 3, .45)]
CYAN, ORANGE, MUTED = (55, 220, 213), (255, 170, 83), (143, 162, 187)
GREEN, RED = (70, 220, 135), (245, 75, 90)


def autopilot(readings):
    """Return steering (-1..1) and throttle (-1..1) from left/front/right ranges."""
    left, front, right = readings
    if front < 1.4:
        return (1.0 if left > right else -1.0), -0.25
    if left < 1.0:
        return -0.65, 0.55
    if right < 1.0:
        return 0.65, 0.55
    return 0.0, 0.75


def main():
    fc.GAME("frameCraft | Robot Sensors", window=(W, H), fps=60, background=(12, 19, 32))
    fc.SCENE("robot_sensors")

    @fc.SCENE_BUILD("robot_sensors")
    def build(ctx):
        ctx.vars.update(x=-5.0, y=0.0, angle=0.0, speed=0.0, auto=False)
        world = ph.World(gravity=(0, 0))
        for i, wall in enumerate(WALLS):
            world.add("wall" + str(i), ph.Box(position=(wall[0] + wall[2] / 2, wall[1] + wall[3] / 2), size=(wall[2], wall[3]), static=True))
        ctx.vars["world"] = world
        fc.BIND("left", ["left"]); fc.BIND("right", ["right"])
        fc.BIND("forward", ["up"]); fc.BIND("back", ["down"])
        fc.BIND("auto", ["a"]); fc.BIND("reset", ["r"])
        car = fc.ENTITY("robot", ORIGIN)
        fc.RECT("robot", 38, 28)
        overlay = fc.ENTITY("world_geometry", (0, 0))

        def update(frame):
            v = frame.vars
            if frame.pressed("reset"):
                v.update(x=-5.0, y=0.0, angle=0.0, speed=0.0, auto=False)
            if frame.pressed("auto"):
                v["auto"] = not v["auto"]
            world, x, y = v["world"], v["x"], v["y"]
            readings, endpoints = [], []
            for offset in (0, 32, -32):
                a = v["angle"] + offset
                direction = (math.cos(math.radians(a)), math.sin(math.radians(a)))
                hit = world.raycast((x, y), direction, max_distance=MAX_RANGE)
                distance = hit["distance"] if hit else MAX_RANGE
                readings.append(distance)
                endpoints.append((x + direction[0] * distance, y + direction[1] * distance))
            if v["auto"]:
                steer, throttle = autopilot(readings)
            else:
                keys = pygame.key.get_pressed()
                steer = keys[pygame.K_RIGHT] - keys[pygame.K_LEFT]
                throttle = keys[pygame.K_UP] - keys[pygame.K_DOWN]
            dt = min(frame.dt, .05)
            v["angle"] += steer * 125 * dt
            v["speed"] = max(-2.0, min(3.2, v["speed"] + throttle * 3 * dt))
            v["speed"] *= .985
            nx = x + math.cos(math.radians(v["angle"])) * v["speed"] * dt
            ny = y + math.sin(math.radians(v["angle"])) * v["speed"] * dt
            if world.raycast((nx, ny), (1, 0), max_distance=.45) is None and world.raycast((nx, ny), (-1, 0), max_distance=.45) is None:
                v["x"], v["y"] = nx, ny
            car.x, car.y = ORIGIN[0] + v["x"] * SCALE, ORIGIN[1] - v["y"] * SCALE
            points = [(-19, -11), (12, -11), (20, 0), (12, 11), (-19, 11)]
            rotated = [(px * math.cos(math.radians(v["angle"])) - py * math.sin(math.radians(v["angle"])), -(px * math.sin(math.radians(v["angle"])) + py * math.cos(math.radians(v["angle"])))) for px, py in points]
            gfx.set_gfx(car, [gfx.P_POLY(rotated, fill=CYAN, outline=(238, 250, 255), width=2), gfx.P_LINE(0, 0, 16, 0, color=ORANGE, width=3)])
            geometry = []
            bounds = [(-8, -5.5), (8, -5.5), (8, 5.5), (-8, 5.5)]
            geometry.append(gfx.P_POLY([(ORIGIN[0] + x * SCALE, ORIGIN[1] - y * SCALE) for x, y in bounds], fill=None, outline=(82, 105, 137), width=2))
            for wall in WALLS:
                wx, wy, ww, wh = wall
                geometry.append(gfx.P_RECT(ORIGIN[0] + (wx + ww / 2) * SCALE - ww * SCALE / 2, ORIGIN[1] - (wy + wh / 2) * SCALE - wh * SCALE / 2, ww * SCALE, wh * SCALE, fill=ORANGE, outline=(255, 220, 180), width=1, anchor="topleft"))
            for i, endpoint in enumerate(endpoints):
                geometry.append(gfx.P_LINE(ORIGIN[0] + x * SCALE, ORIGIN[1] - y * SCALE, ORIGIN[0] + endpoint[0] * SCALE, ORIGIN[1] - endpoint[1] * SCALE, color=RED if world.raycast((x, y), (math.cos(math.radians(v["angle"] + (0, 32, -32)[i])), math.sin(math.radians(v["angle"] + (0, 32, -32)[i]))), max_distance=MAX_RANGE) else GREEN, width=3, z=2))
                ui.UI_TEXT("distance" + str(i), 28 + i * 170, 560, ("FRONT" if i == 0 else ("LEFT FRONT" if i == 1 else "RIGHT FRONT")) + "  %.1f m" % readings[i], size=16, color=CYAN)
            gfx.set_gfx(overlay, geometry)
            ui.UI_TEXT("title", 26, 18, "ROBOT SENSORS", size=27, color=CYAN)
            ui.UI_TEXT("controls", 26, 54, "ARROWS drive   A autopilot: " + ("ON" if v["auto"] else "OFF") + "   R reset", size=17, color=MUTED)
        fc.RULE(update)
    fc.START_STANDALONE("robot_sensors")


if __name__ == "__main__":
    main()
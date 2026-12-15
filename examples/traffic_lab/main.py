"""Procedural traffic intersection with teachable vehicle controllers."""
import math
import pygame
import frameCraft as fc
import frameCraftGFX as gfx
import frameCraftUI as ui

W, H = 900, 620
CYAN, RED, AMBER, GREEN = (55, 220, 213), (245, 75, 90), (255, 181, 65), (70, 220, 135)
MUTED = (143, 162, 187)
STARTS = ((470, 565, -90), (430, 55, 90), (155, 290, 0), (745, 330, 180))


def vehicle_graphics(data):
    """Build a detailed car, with its local forward direction pointing right."""
    body = (100, 105, 116) if data["crashed"] else data["color"]
    parts = [
        (-11, -9, 22, 18, body, 2),
        (-4, -7, 9, 14, (173, 218, 232), 3),
        (-4, -6, 8, 5, (39, 57, 75), 4),
        (-4, 1, 8, 5, (39, 57, 75), 4),
    ]
    for x in (-11, 6):
        for y in (-11, 7):
            parts.append((x, y, 5, 4, (22, 25, 32), 1))
    parts.extend(((13, -7, 3, 4, (255, 245, 177), 5),
                  (13, 3, 3, 4, (255, 245, 177), 5),
                  (-16, -7, 3, 4, (255, 70, 64), 5),
                  (-16, 3, 3, 4, (255, 70, 64), 5)))
    angle = math.radians(data["angle"])
    rotated = []
    for x, y, w, h, fill, z in parts:
        # Transform primitive corners to keep all details aligned to travel.
        corners = [(x,y),(x+w,y),(x+w,y+h),(x,y+h)]
        points = [(a*math.cos(angle)-b*math.sin(angle), -(a*math.sin(angle)+b*math.cos(angle))) for a,b in corners]
        rotated.append(gfx.P_POLY(points, fill=fill, z=z))
    return rotated


def drive_vehicle(vehicle, lead_distance, light_red, unsafe):
    """Return throttle; unsafe mode intentionally ignores traffic signals and leads."""
    if unsafe:
        return 1.0
    if light_red or lead_distance < 48:
        return -1.0
    if lead_distance < 100:
        return 0.2
    return 0.75


def main():
    fc.GAME("frameCraft | Traffic Lab", window=(W, H), fps=60, background=(13, 19, 32))
    fc.SCENE("traffic_lab")

    @fc.SCENE_BUILD("traffic_lab")
    def build(ctx):
        ctx.vars.update(paused=False, unsafe=False, phase=0.0, crossings=0, crashes=0, particles=[])
        fc.BIND("pause", ["space"]); fc.BIND("mode", ["a"]); fc.BIND("reset", ["r"])
        road = fc.ENTITY("intersection_roads", (450, 310))
        road_parts = [
            gfx.P_RECT(-450, -95, 900, 190, fill=(68, 75, 86), z=0, anchor="topleft"),
            gfx.P_RECT(-95, -310, 190, 620, fill=(68, 75, 86), z=0, anchor="topleft"),
            gfx.P_RECT(-450, -104, 900, 8, fill=(238, 220, 150), z=1, anchor="topleft"),
            gfx.P_RECT(-450, 96, 900, 8, fill=(238, 220, 150), z=1, anchor="topleft"),
            gfx.P_RECT(-104, -310, 8, 620, fill=(238, 220, 150), z=1, anchor="topleft"),
            gfx.P_RECT(96, -310, 8, 620, fill=(238, 220, 150), z=1, anchor="topleft"),
        ]
        for offset in range(-400, 401, 40):
            if abs(offset) > 110:
                road_parts.extend((gfx.P_RECT(offset - 11, -1.5, 22, 3, fill=(220, 220, 210), z=1, anchor="topleft"), gfx.P_RECT(-1.5, offset - 11, 3, 22, fill=(220, 220, 210), z=1, anchor="topleft")))
        road_parts.extend((gfx.P_RECT(-41, -112, 82, 5, fill=(255, 255, 255), z=2, anchor="topleft"), gfx.P_RECT(-41, 107, 82, 5, fill=(255, 255, 255), z=2, anchor="topleft"), gfx.P_RECT(-112, -41, 5, 82, fill=(255, 255, 255), z=2, anchor="topleft"), gfx.P_RECT(107, -41, 5, 82, fill=(255, 255, 255), z=2, anchor="topleft")))
        gfx.set_gfx(road, road_parts)
        entities = []
        for i, start in enumerate(STARTS):
            ent = fc.ENTITY("traffic_car_" + str(i), (start[0], start[1]))
            fc.RECT(ent.name, 34, 20)
            ent.data.update(x=float(start[0]), y=float(start[1]), angle=float(start[2]), speed=0.0, crossed=False, crashed=False, crash_timer=0.0, color=(CYAN, AMBER, (166, 133, 255), (255, 122, 150))[i])
            entities.append(ent)
        ctx.vars["cars"] = entities

        def update(frame):
            v, dt = frame.vars, min(frame.dt, .05)
            if frame.pressed("pause"): v["paused"] = not v["paused"]
            if frame.pressed("mode"): v["unsafe"] = not v["unsafe"]
            if frame.pressed("reset"):
                fc.SCENE_CHANGE("traffic_lab")
                return
            if not v["paused"]:
                v["phase"] += dt
                cycle = v["phase"] % 14
                green_vertical = cycle < 6
                yellow_vertical = 6 <= cycle < 7
                green_horizontal = 7 <= cycle < 13
                yellow_horizontal = 13 <= cycle < 14
                for i, ent in enumerate(v["cars"]):
                    d = ent.data
                    if d["crashed"]:
                        d["crash_timer"] -= dt
                        d["speed"] = 0
                        if d["crash_timer"] <= 0:
                            sx, sy, _ = STARTS[i]
                            d.update(x=float(sx), y=float(sy), speed=0.0, crossed=False, crashed=False)
                        continue
                    lead = 999
                    for j, other in enumerate(v["cars"]):
                        if i != j and abs(d["angle"] - other.data["angle"]) % 180 < 20:
                            dist = math.hypot(d["x"] - other.data["x"], d["y"] - other.data["y"])
                            if dist > 1: lead = min(lead, dist)
                    vertical = i in (0, 1)
                    axis_green = green_vertical if vertical else green_horizontal
                    axis_yellow = yellow_vertical if vertical else yellow_horizontal
                    red = not axis_green and not axis_yellow
                    if vertical:
                        at_stop = (i == 0 and d["y"] <= 425) or (i == 1 and d["y"] >= 195)
                    else:
                        at_stop = (i == 2 and d["x"] >= 265) or (i == 3 and d["x"] <= 635)
                    red = red and at_stop
                    throttle = drive_vehicle(d, lead, red, v["unsafe"])
                    d["speed"] = max(0, min(120, d["speed"] + throttle * 65 * dt))
                    rad = math.radians(d["angle"])
                    d["x"] += math.cos(rad) * d["speed"] * dt
                    d["y"] += math.sin(rad) * d["speed"] * dt
                    inside = 330 < d["x"] < 570 and 210 < d["y"] < 410
                    if inside:
                        d["crossed"] = True
                    if d["crossed"] and not inside:
                        d["crossed"] = False
                        v["crossings"] += 1
                    if d["x"] < -40 or d["x"] > W + 40 or d["y"] < -40 or d["y"] > H + 40:
                        sx, sy, _ = STARTS[i]
                        d.update(x=float(sx), y=float(sy), speed=0.0, crossed=False)
                for i in range(len(v["cars"])):
                    for j in range(i + 1, len(v["cars"])):
                        a, b = v["cars"][i].data, v["cars"][j].data
                        if not a["crashed"] and not b["crashed"] and math.hypot(a["x"] - b["x"], a["y"] - b["y"]) < 24:
                            a["crashed"] = b["crashed"] = True
                            a["crash_timer"] = b["crash_timer"] = .8
                            a["speed"] = b["speed"] = 0.0
                            v["crashes"] += 1
                            gfx.effect("sparks", (a["x"], a["y"]), intensity=1.2, duration=.45)
                            gfx.effect("dust", (a["x"], a["y"]), intensity=.8, duration=.8)
                            gfx.effect("smoke", (a["x"], a["y"]), intensity=.6, duration=1.0)
            for ent in v["cars"]:
                d = ent.data; ent.x, ent.y = d["x"], d["y"]
                gfx.set_gfx(ent, vehicle_graphics(d))
            cycle = v["phase"] % 14
            vertical_green, vertical_yellow = cycle < 6, 6 <= cycle < 7
            horizontal_green, horizontal_yellow = 7 <= cycle < 13, 13 <= cycle < 14
            def signal(x, y, green, yellow):
                colors = (RED if not green and not yellow else (45,48,53), AMBER if yellow else (45,48,53), GREEN if green else (45,48,53))
                items = [gfx.P_RECT(x-10,y-23,20,48,fill=(24,27,34),z=5,anchor="topleft")]
                for k, color in enumerate(colors):
                    items.append(gfx.P_CIRCLE(x,y-15+k*15,5,fill=color,z=6))
                return items
            signal_parts = signal(-75,-75,vertical_green,vertical_yellow) + signal(75,75,vertical_green,vertical_yellow) + signal(75,-75,horizontal_green,horizontal_yellow) + signal(-75,75,horizontal_green,horizontal_yellow)
            gfx.set_gfx(road, road_parts + signal_parts)
            ui.UI_TEXT("traffic_title", 24, 15, "TRAFFIC LAB", size=26, color=CYAN)
            ui.UI_TEXT("traffic_controls", 24, 49, "SPACE pause   A safe / unsafe autopilot   R reset", size=16, color=MUTED)
            ui.UI_TEXT("traffic_stats", 24, 77, "Crossings %d    Collisions %d    Mode %s    Signal %s" % (v["crossings"], v["crashes"], "UNSAFE" if v["unsafe"] else "SAFE", "NS GREEN" if vertical_green else "EW GREEN"), size=17, color=RED if v["unsafe"] else GREEN)
        fc.RULE(update)
    fc.START_STANDALONE("traffic_lab")


if __name__ == "__main__":
    main()
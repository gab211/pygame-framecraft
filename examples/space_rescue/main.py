# Space Rescue | Collect all six escape pods. Avoid rocks and drones.
import frameCraft as fc
import frameCraftGFX as gfx
import frameCraftUI as ui

W, H = 1000, 680
CYAN = (90, 245, 239)
GOLD = (255, 202, 88)
INK = (11, 22, 46)
fc.GAME("Space Rescue", window=(W, H), background=(6, 11, 28))
fc.SCENE("flight")


def actor(name, x, y, tag, size, parts):
    e = fc.ENTITY(name, (x, y), tag=tag)
    fc.RECT(name, size, size, trigger=True)
    gfx.set_gfx(e, parts)
    return e


@fc.SCENE_BUILD("flight")
def build(ctx):
    fc.BACKGROUND("space", seed=17)
    ui.UI_THEME_PRESET("dark")
    state = {"pods": 0, "life": 3, "guard": 0.0, "mode": "ready", "time": 0.0}
    hero = actor("pilot", 500, 485, "pilot", 32, gfx.ship(52))
    fc.ANIMATE_GFX("pilot", [gfx.ship(52), gfx.ship(52, thrust=True)], fps=6)
    fc.CAMERA_BOUNDS(0, 0, W, H)
    fc.CAMERA_FOLLOW("pilot", smooth=0.15, deadzone=(220, 150))
    for i, (x, y) in enumerate([(105, 125), (500, 135), (895, 125),
                                (110, 510), (500, 330), (890, 510)]):
        name = "pod" + str(i)
        parts = [gfx.P_CIRCLE(0, 0, 23, fill=None, outline=CYAN, width=2)]
        actor(name, x, y, "pod", 40, parts + gfx.robot(32, accent=CYAN))
        fc.ANIMATE(name, "y", y + 12, 0.85, easing="sine", repeat=True, pingpong=True)
    for i, (x, y) in enumerate([(270, 165), (738, 165), (310, 420), (690, 420)]):
        actor("rock" + str(i), x, y, "danger", 55, gfx.asteroid(73, seed=i+3))
    actor("drone", 140, 258, "danger", 43, gfx.ufo(68, accent=(255, 70, 95)))
    actor("hunter", 850, 330, "danger", 35, gfx.ufo(52, color=(225, 58, 97)))

    controls = [("left", "a", "<"), ("right", "d", ">"), ("up", "w", "^"),
                ("down", "s", "v"), ("go", "space", "START / NEU"), ("pause", "p", "PAUSE")]
    layout = ui.Layout(W, H, padding=14)
    row = ui.Row(layout.bottom(55), len(controls), gap=8)
    for i, (action, key, label) in enumerate(controls):
        fc.BIND(action, [key, action] if i < 4 else key)
        fc.VBUTTON("btn_" + action, action, row[i], label)

    def hud(c):
        return "KAPSELN  %d / 6      SCHILD  %d      ZEIT  %.1f s" % (
            state["pods"], state["life"], state["time"])

    def message(c):
        if fc.IS_PAUSED():
            return "PAUSE   /   P zum Fortsetzen"
        return {"ready": "Rette 6 Kapseln   |   LEERTASTE zum Start",
                "won": "ALLE GERETTET   /   Leertaste: neue Mission",
                "lost": "SIGNAL VERLOREN   /   Leertaste: erneut",
                "play": ""}[state["mode"]]

    ui.UI_TEXT("title", 20, 20, "SPACE  /  RESCUE", color=CYAN, bg=INK, size=23)
    ui.UI_TEXT("score", W-20, 20, anchor="topright", bind=hud, color=GOLD, bg=INK, size=21)
    ui.UI_TEXT("hint", W//2, 570, "WASD / Pfeile    |    P  Pause    |    Abstand zu UFOs und Felsen halten",
               anchor="center", size=17, bg=INK)
    ui.UI_TEXT("banner", W//2, 305, anchor="center", bind=message, size=29,
               bg=INK, pad=10, color=CYAN, z=10)

    def finish(mode):
        state["mode"] = mode
        fc.STOP_BEHAVIOR("hunter")
        fc.STOP_BEHAVIOR("drone")
        hero.vx = hero.vy = 0
        ui.UI_HIDE("banner", False)
        fc.SHOW("pilot", mode == "won")
        gfx.effect("confetti" if mode == "won" else "explosion", (hero.x, hero.y))
        fc.SOUND("powerup" if mode == "won" else "explosion")

    def rescue(c, player, pod):
        if state["mode"] != "play":
            return
        gfx.effect("sparks", (pod.x, pod.y))
        fc.DESTROY(pod.name)
        state["pods"] += 1
        fc.SOUND("pickup")
        if state["pods"] == 6:
            finish("won")

    def damage(c, player, hazard):
        if state["mode"] != "play" or state["guard"] > 0:
            return
        state["life"] -= 1
        state["guard"] = 1.6
        fc.CAMERA_SHAKE(6, 0.2)
        fc.FLASH((185, 48, 69), 0.09)
        if state["life"] == 0:
            finish("lost")
        else:
            fc.SOUND("hit")
            hero.x, hero.y = 500, 485
            hero.vx = hero.vy = 0

    def update(c):
        if state["mode"] != "play":
            if c.pressed("go"):
                if state["mode"] != "ready":
                    fc.TRANSITION("flight", effect="iris", duration=0.45)
                    return
                state["mode"] = "play"
                ui.UI_HIDE("banner")
                fc.SOUND_SEQUENCE("launch", [(0, "switch"), (0.12, "thrust")])
                fc.PATROL("drone", [(140, 258), (860, 258)], speed=165)
                fc.CHASE("hunter", "pilot", speed=78)
            return
        if c.pressed("pause"):
            ui.UI_HIDE("banner", False)
            fc.PAUSE()
            return
        state["time"] += c.dt
        state["guard"] = max(0, state["guard"] - c.dt)
        fc.SHOW("pilot", int(state["guard"]*10) % 2 == 0)
        hero.x = max(30, min(W-30, hero.x))
        hero.y = max(85, min(535, hero.y))
        dx = int(c.down("right")) - int(c.down("left"))
        dy = int(c.down("down")) - int(c.down("up"))
        speed = 215 if dx and dy else 305
        hero.vx, hero.vy = dx*speed, dy*speed

    def paused(c):
        if c.pressed("pause"):
            fc.RESUME()
            ui.UI_HIDE("banner")

    fc.RULE(update)
    fc.PAUSE_RULE(paused)
    fc.ON_COLLIDE("pilot", "pod", rescue)
    fc.ON_COLLIDE("pilot", "danger", damage)


if __name__ == "__main__":
    fc.START("flight")

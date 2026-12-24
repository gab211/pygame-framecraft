# Physics Racing Lab | Accelerate for 5 seconds, then brake to rest.
import frameCraft as fc
import frameCraftGFX as gfx
import frameCraftUI as ui
import frameCraftSim as sim

W, H = 1000, 700
BLUE, GOLD = (64, 224, 242), (255, 181, 60)
WHITE, ROAD = (228, 238, 250), (37, 51, 72)
fc.GAME("Physics Racing Lab", window=(W, H), background=(12, 21, 37))
fc.SCENE("lab")


def motion(t, acceleration, brake):
    # Constant acceleration, then constant deceleration. SI units.
    drive = min(t, 5.0)
    peak = acceleration * drive
    braking = min(max(0.0, t-5.0), peak / brake)
    distance = 0.5*acceleration*drive**2 + peak*braking - 0.5*brake*braking**2
    return distance, max(0.0, peak-brake*braking)


@fc.SCENE_BUILD("lab")
def build(ctx):
    ui.UI_THEME_PRESET("dark")
    params = {"a": 4.0, "b": 5.0}
    accel = sim.ParameterBinding(params, "a", 1, 6, step=0.5, precision=1)
    brake = sim.ParameterBinding(params, "b", 3, 10, step=0.5, precision=1)
    accel.bind_actions("more_a", "less_a")
    brake.bind_actions("more_b", "less_b")
    run = {"t": 0.0, "phase": "Bereit", "active": False, "queue": [],
           "a": 4.0, "b": 5.0, "results": "", "last": -1.0}
    controls = [("less_a", "q", "Q  Gas -"), ("more_a", "w", "W  Gas +"),
                ("less_b", "a", "A  Bremse -"), ("more_b", "s", "S  Bremse +"),
                ("start", "space", "START"), ("batch", "v", "V  Serie"), ("reset", "r", "R  Reset")]
    layout = ui.Layout(W, H, padding=16)
    buttons = ui.Row(layout.bottom(52), len(controls), gap=7)
    for i, (action, key, label) in enumerate(controls):
        fc.BIND(action, key)
        fc.VBUTTON("btn_" + action, action, buttons[i], label)

    ui.UI_TEXT("title", 22, 16, "PHYSICS  /  RACING LAB", size=25, color=WHITE)
    ui.UI_TEXT("task", W-22, 19, "5 s beschleunigen, dann bremsen. Wer steht zuerst?",
               anchor="topright", size=18, color=WHITE)
    ui.UI_TEXT("values", 22, 60, size=21, color=BLUE,
               bind=lambda c: "A    Gas %.1f m/s^2     Bremse %.1f m/s^2" % (params["a"], params["b"]))
    ui.UI_TEXT("ref", W-22, 60, "B    Referenz: 4.0 / 6.0 m/s^2", anchor="topright", size=21, color=GOLD)
    ui.UI_TEXT("phase", 22, 275, size=20, color=WHITE,
               bind=lambda c: "%s    |    t = %.2f s" % (run["phase"], run["t"]))
    ui.UI_TEXT("results", 22, 584, size=18, color=WHITE,
               bind=lambda c: run["results"] or "V: Vergleiche die Bremswege bei 3, 6 und 9 m/s^2. Gas bleibt gleich.")

    chart = ui.LineChart("speed", (22, 318, W-44, 248), title="Geschwindigkeit / Zeit (s)",
                         unit="m/s", minimum=0, maximum=32, limit=400)
    cars, tracks = [], []
    for i, (name, y, color) in enumerate([("A", 134, BLUE), ("B", 220, GOLD)]):
        lane = fc.ENTITY("lane"+name, (0, y))
        parts = [gfx.P_RECT(18, -36, W-36, 72, fill=ROAD)]
        for m in range(0, 226, 25):
            x = 56 + 3*m
            parts.append(gfx.P_LINE(x, -35, x, -23, color=WHITE))
            parts.append(gfx.P_LINE(x, 23, x, 35, color=WHITE))
        gfx.set_gfx(lane, parts)
        car = fc.ENTITY(name, (56, y))
        gfx.set_gfx(car, gfx.car(size=54, color=color))
        cars.append(car)
        trail = gfx.Trail(limit=180, color=color, width=3, spacing=2)
        fc.TRAIL("path"+name, trail)
        tracks.append(trail)
        chart.set_color(name, color)
        ui.UI_TEXT("info"+name, W-32, y, anchor="right", size=18, color=color,
                   bind=lambda c, e=car: e.data["readout"])
        car.data["readout"] = name + "    0.0 m    0.0 m/s"

    def start():
        run.update(t=0.0, active=True, phase="Gas", last=0.0, a=params["a"], b=params["b"])
        chart.clear()
        for i, label in enumerate(["A", "B"]):
            chart.add(0, 0, series=label)
            tracks[i].clear()
            cars[i].x = 56

    def update(c):
        if c.pressed("reset"):
            fc.RESET("lab")
            return
        if not run["active"]:
            changed = accel.update_actions(c)
            if brake.update_actions(c) or changed:
                run["phase"] = "Neu eingestellt"
                run["results"] = "START fuer neue Messung. Diagramm zeigt den letzten Lauf."
            if c.pressed("batch"):
                run["queue"] = [6.0, 9.0]
                brake.set(3.0)
                run["results"] = "Bremsweg A: "
                start()
            elif c.pressed("start"):
                run["results"] = ""
                start()
            else:
                return
        end = 5.0 + max(20.0/6.0, 5.0*run["a"]/run["b"])
        t = min(end, run["t"] + c.dt)
        run["t"] = t
        run["phase"] = "Gas" if t < 5 else "Bremsen"
        sample = t-run["last"] >= 0.05 or t >= end
        for i, (name, a, b) in enumerate([("A", run["a"], run["b"]), ("B", 4.0, 6.0)]):
            x, v = motion(t, a, b)
            car = cars[i]
            car.x = 56 + 3*x
            car.data["readout"] = "%s   %5.1f m    %4.1f m/s" % (name, x, v)
            tracks[i].add(car.x, car.y-39)
            if sample:
                chart.add(t, v, series=name)
        if sample:
            run["last"] = t
        if t >= end:
            run["active"] = False
            run["phase"] = "Stillstand"
            distance = (5*run["a"])**2 / (2*run["b"])
            run["results"] += "   b=%.1f: %.2f m" % (run["b"], distance)
            if run["queue"]:
                brake.set(run["queue"].pop(0))
                start()

    fc.RULE(update)


if __name__ == "__main__":
    fc.START("lab")

# -*- coding: utf-8 -*-
"""Traffic Lab: signal-controlled traffic and repeatable 2D crash experiments.

1 = safe traffic, 2 = side impact, 3 = red-light crash.
A toggles the automatic showcase; SPACE pauses physics; R repeats the scene.
All vehicle motion and impacts use frameCraftPhysics (zero gravity).
"""
import math
import frameCraft as fc
import frameCraftGFX as gfx
import frameCraftUI as ui
import frameCraftPhysics as ph

W, H = 900, 620
CX, CY = 450, 310
SCALE = 14.0
ROAD = 7.0
LANE = 3.0
CAR_L, CAR_W = 4.2, 1.85
STOP = ROAD + 0.9 + CAR_L / 2.0
EXIT = ROAD + CAR_L / 2.0
CYAN = (55, 220, 213)
RED = (245, 75, 90)
AMBER = (255, 181, 65)
GREEN = (70, 220, 135)
WHITE = (235, 242, 249)
MUTED = (143, 162, 187)
COLORS = (CYAN, AMBER, (166, 133, 255), (255, 122, 150))
TITLES = {1: '01 / CONTROLLED TRAFFIC', 2: '02 / SIDE IMPACT',
          3: '03 / RED-LIGHT CRASH'}


def screen(x, y):
    return CX + x * SCALE, CY - y * SCALE


def direction(angle):
    r = math.radians(angle)
    return math.cos(r), math.sin(r)


def signal_state(t):
    """NS and EW phases; both axes stay red during clearance intervals."""
    t %= 19.0
    if t < 5.0:
        return 'GREEN', 'RED'
    if t < 6.5:
        return 'YELLOW', 'RED'
    if t < 9.5:
        return 'RED', 'RED'
    if t < 14.5:
        return 'RED', 'GREEN'
    if t < 16.0:
        return 'RED', 'YELLOW'
    return 'RED', 'RED'


def road_graphics():
    parts = []

    def rect(x, y, w, h, color, z=0):
        parts.append(gfx.P_RECT(x, y, w, h, fill=color, z=z, anchor='topleft'))

    r = ROAD * SCALE
    asphalt, edge = (61, 70, 82), (138, 153, 166)
    # Road primitives use local pixel coordinates relative to the intersection.
    rect(-CX, -r, W, 2*r, asphalt)
    rect(-r, -CY, 2*r, H, asphalt)
    for x, w in ((-CX, CX-r), (r, CX-r)):
        for y in (-r-4, r):
            rect(x, y, w, 4, edge, 1)
    for y, h in ((-CY, CY-r), (r, CY-r)):
        for x in (-r-4, r):
            rect(x, y, 4, h, edge, 1)
    for x in range(-440, 441, 40):
        if abs(x) > r+24:
            rect(x-10, -1.5, 20, 3, (196, 205, 213), 1)
    for y in range(-300, 301, 40):
        if abs(y) > r+24:
            rect(-1.5, y-10, 3, 20, (196, 205, 213), 1)
    # Stop lines cover only the incoming lane (right-hand traffic).
    line = (ROAD+0.9)*SCALE
    rect(-line-2, 5, 4, r-10, WHITE, 2)  # west -> east
    rect(line-2, -r+5, 4, r-10, WHITE, 2)  # east -> west
    rect(-r+5, -line-2, r-10, 4, WHITE, 2)  # north -> south
    rect(5, line-2, r-10, 4, WHITE, 2)  # south -> north
    return parts


def light_graphics(ns, ew):
    parts = []
    off = (49, 56, 65)
    # Place signal heads outside the actual vehicle lanes.
    for x, y, state in ((-119, -119, ns), (119, 119, ns),
                        (-119, 119, ew), (119, -119, ew)):
        parts.append(gfx.P_RECT(x-10, y-23, 20, 46, fill=(19, 24, 31),
                                z=3, anchor='topleft'))
        for k, (name, color) in enumerate((('RED', RED), ('YELLOW', AMBER),
                                           ('GREEN', GREEN))):
            parts.append(gfx.P_CIRCLE(x, y-14+k*14, 5,
                                      fill=color if state == name else off, z=4))
    return parts


def vehicle_graphics(body, color, crashed, braking):
    """Layered car silhouette; heading is the actual physics angle (y up)."""
    # Model dimensions match the collider; local forward direction is +x.
    half_l, half_w = body.width*SCALE/2, body.height*SCALE/2
    l, w = half_l, half_w
    c, s = direction(body.angle)
    parts = []

    def poly(points, fill, z):
        pts = [(x*c-y*s, -(x*s+y*c)) for x, y in points]
        parts.append(gfx.P_POLY(pts, fill=fill, z=z))

    def rect(x, y, width, height, fill, z):
        poly([(x,y), (x+width,y), (x+width,y+height), (x,y+height)], fill, z)

    for x in (-l*.72, l*.42):
        for y in (-w, w*.72):
            rect(x, y, l*.28, w*.28, (15, 20, 27), 0)
    paint = (101, 105, 117) if crashed else color
    poly([(-l,-w*.68), (-l*.82,-w*.9), (l*.72,-w*.9), (l,-w*.62),
          (l,w*.62), (l*.72,w*.9), (-l*.82,w*.9), (-l,w*.68)], paint, 1)
    rect(-l*.43, -w*.65, l*.83, w*1.3, (26, 42, 58), 2)
    rect(-l*.31, -w*.59, l*.43, w*1.18, paint, 3)
    rect(l*.14, -w*.54, l*.23, w*1.08, (125, 174, 193), 3)
    rect(-l*.41, -w*.54, l*.13, w*1.08, (88, 123, 142), 3)
    for y in (-w*.62, w*.32):
        rect(l*.83, y, l*.13, w*.30, (255, 245, 192), 4)
        rect(-l*.96, y, l*.13, w*.30, (255, 48, 48) if braking else (183, 52, 65), 4)
    return parts


class TrafficLab(object):
    def __init__(self):
        self.mode = 2
        self.auto = True
        self.paused = False
        self.reset(2)

    def reset(self, mode):
        self.mode = mode
        self.world = ph.World(gravity=(0, 0), fixed_dt=1.0/120, max_steps=8)
        self.cars = []
        self.time = 0.0
        self.crossings = 0
        self.crashes = 0
        self.impact_time = None
        self.impact_speed = 0.0
        self.impact_impulse = 0.0
        self.smoke_time = 0.0
        self.skids = []
        self.launched = (mode == 1)
        if mode == 1:
            self.add_car((LANE, -19), 90, 0, COLORS[0], axis=0)
            self.add_car((-LANE, 19), -90, 0, COLORS[1], axis=0)
            self.add_car((-28, -LANE), 0, 5, COLORS[2], axis=1)
            self.add_car((28, LANE), 180, 3, COLORS[3], axis=1)
        elif mode == 2:
            # Target stands in the intersection. Offset impact creates torque.
            self.add_car((0, 0.9), 90, 0, COLORS[0], mass=1150)
            self.add_car((-25, -0.5), 0, 22, COLORS[3], mass=1550)
        else:
            # Both vehicles arrive at the same crossing point at about 1 s.
            self.add_car((LANE, -16), 90, 13, COLORS[1], mass=1250)
            self.add_car((-24, -LANE), 0, 27, COLORS[3], mass=1650)

    def add_car(self, position, angle, speed, color, mass=1350, axis=None):
        body = self.world.add('car_'+str(len(self.cars)), ph.Box(
            position=position, angle=angle, size=(CAR_L, CAR_W), mass=mass,
            restitution=0.25, friction=0.65, fixed_rotation=False,
            angular_damping=0.8))
        dx, dy = direction(angle)
        car = {'body': body, 'color': color, 'start': position, 'angle': angle,
               'direction': (dx, dy), 'initial_speed': speed, 'axis': axis,
               'committed': False, 'counted': False, 'crashed': False,
               'braking': False, 'crash_at': None}
        self.cars.append(car)
        if self.launched:
            body.set_velocity((dx*speed, dy*speed))

    def signals(self):
        if self.mode == 1:
            return signal_state(self.time)
        if self.mode == 2:
            return 'RED', 'RED'
        return 'GREEN', 'RED'

    def respawn(self, car):
        b = car['body']
        b.set_position(car['start'])
        b.set_angle(car['angle'])
        b.set_velocity((0, 0))
        b.set_angular_velocity(0)
        b.drag = 0.0
        car.update(committed=False, counted=False, crashed=False,
                   braking=False, crash_at=None)

    def drive(self, car, signal, dt):
        """Brake for a stop line, but never stop a committed car mid-crossing."""
        b = car['body']
        dx, dy = car['direction']
        p = b.x*dx+b.y*dy
        speed = max(0.0, b.vx*dx+b.vy*dy)
        if car['crashed']:
            if self.time-car['crash_at'] > 4.0:
                self.respawn(car)
            return
        if p > EXIT and car['committed'] and not car['counted']:
            self.crossings += 1
            car['counted'] = True
        edge = (W/2.0 if car['axis'] == 1 else H/2.0)/SCALE
        if p > edge+CAR_L/2:
            self.respawn(car)
            return
        distance = max(0.0, -STOP-p)
        brake, cruise = 6.5, 10.0
        if not car['committed'] and not car['counted']:
            if p >= -STOP+0.02 or (signal == 'YELLOW' and speed > 1.0 and
                                    distance < speed*speed/(2*brake)+0.4):
                car['committed'] = True
        stopping = (signal != 'GREEN' and not car['committed'] and not car['counted'])
        target = min(cruise, math.sqrt(2*brake*distance)) if stopping else cruise
        new_speed = max(0.0, min(speed+3.0*dt, max(target, speed-brake*dt)))
        if stopping:
            # Discrete-step safeguard: the front bumper stays behind the line.
            new_speed = min(new_speed, distance/max(dt, 1e-6))
        elif not car['committed'] and p+new_speed*dt >= -STOP:
            car['committed'] = True
        car['braking'] = new_speed < speed-0.02 or (stopping and new_speed < 0.1)
        b.set_velocity((dx*new_speed, dy*new_speed))

    def collision(self, info):
        involved = [car for car in self.cars if car['body'] in (info.body_a, info.body_b)]
        if len(involved) != 2 or all(car['crashed'] for car in involved):
            return
        if info.approach_speed < 0.8:
            return
        self.crashes += 1
        self.impact_time = self.time
        self.impact_speed = info.approach_speed*3.6
        self.impact_impulse = info.normal_impulse
        for car in involved:
            car['crashed'] = True
            car['crash_at'] = self.time
            car['braking'] = False
            # Rolling/skidding resistance after impact. No scripted kick or spin:
            # the Physics solver alone supplies the collision impulse and torque.
            car['body'].drag = car['body'].mass*1.05
            car['body'].angular_damping = 1.15
        pos = screen(*info.point)
        gfx.effect('sparks', pos, intensity=1.4, duration=0.55)
        gfx.effect('dust', pos, intensity=0.8, duration=0.9)
        if self.mode != 1 and self.impact_speed > 35:
            gfx.effect('explosion', pos, intensity=1.5, duration=0.65)
            gfx.effect('shockwave', pos, intensity=1.0, duration=0.55)
            gfx.effect('debris', pos, intensity=0.9, duration=0.9)
        gfx.effect('smoke', pos, intensity=0.8, duration=1.3)
        self.smoke_time = self.time+0.35

    def update(self, dt):
        self.time += dt
        if self.mode == 1:
            states = self.signals()
            for car in self.cars:
                self.drive(car, states[car['axis']], dt)
        elif not self.launched and self.time >= 0.7:
            self.launched = True
            for car in self.cars:
                dx, dy = car['direction']
                speed = car['initial_speed']
                car['body'].set_velocity((dx*speed, dy*speed))
        self.world.step(dt)
        for event in self.world.events:
            if event['type'] == 'begin':
                self.collision(event['contact'])
        if self.impact_time is not None and self.time >= self.smoke_time:
            self.smoke_time = self.time+0.38
            for car in self.cars:
                if car['crashed'] and self.time-car['crash_at'] < 2.4:
                    b = car['body']
                    gfx.effect('smoke', screen(b.x, b.y), intensity=0.5, duration=0.9)
        # Short persistent skid marks show the physical post-impact trajectory.
        for car in self.cars:
            b = car['body']
            if car['crashed'] and b.speed() > 2.5:
                x, y = screen(b.x, b.y)
                dx, dy = direction(b.angle)
                for side in (-1, 1):
                    offset = side*CAR_W*SCALE*0.35
                    self.skids.append((x-dy*offset, y-dx*offset))
        self.skids = self.skids[-160:]
        if self.auto:
            if self.mode == 1 and self.time >= 20.0:
                self.reset(2)
            elif self.mode != 1 and ((self.impact_time is not None and
                                      self.time-self.impact_time >= 5.0) or self.time >= 10.0):
                self.reset(3 if self.mode == 2 else 1)
        elif self.mode != 1 and ((self.impact_time is not None and
                                 self.time-self.impact_time >= 6.0) or self.time >= 12.0):
            self.reset(self.mode)


def main():
    fc.GAME('frameCraft | Traffic Lab', window=(W, H), fps=60, background=(13, 19, 32))
    fc.SCENE('traffic_lab')

    @fc.SCENE_BUILD('traffic_lab')
    def build(ctx):
        lab = TrafficLab()
        for key, names in (('pause', ['space']), ('auto', ['a']), ('reset', ['r']),
                           ('safe', ['1']), ('side', ['2']), ('red', ['3'])):
            fc.BIND(key, names)
        road = fc.ENTITY('intersection_roads', (CX, CY))
        road_parts = road_graphics()
        gfx.set_gfx(road, road_parts)
        entities = []
        for i in range(4):
            ent = fc.ENTITY('traffic_car_'+str(i), (-300, -300))
            fc.RECT(ent.name, int(CAR_L*SCALE), int(CAR_W*SCALE))
            entities.append(ent)

        def update(frame):
            if frame.pressed('pause'):
                lab.paused = not lab.paused
            if frame.pressed('auto'):
                lab.auto = not lab.auto
            for key, mode in (('safe', 1), ('side', 2), ('red', 3)):
                if frame.pressed(key):
                    lab.auto = False
                    lab.reset(mode)
                    lab.paused = False
            if frame.pressed('reset'):
                lab.reset(lab.mode)
                lab.paused = False
            if not lab.paused:
                lab.update(max(0.0, min(frame.dt, 0.05)))
            ns, ew = lab.signals()
            marks = [gfx.P_CIRCLE(x-CX, y-CY, 1.6, fill=(32, 38, 45), z=2)
                     for x,y in lab.skids]
            gfx.set_gfx(road, road_parts+marks+light_graphics(ns, ew))
            for i, ent in enumerate(entities):
                if i >= len(lab.cars):
                    ent.x, ent.y = -300, -300
                    continue
                car = lab.cars[i]
                b = car['body']
                ent.x, ent.y = screen(b.x, b.y)
                gfx.set_gfx(ent, vehicle_graphics(b, car['color'], car['crashed'], car['braking']))
            accent = GREEN if lab.mode == 1 else (RED if lab.crashes else AMBER)
            ui.UI_TEXT('traffic_title', 22, 14, 'TRAFFIC LAB', size=27, color=CYAN)
            ui.UI_TEXT('traffic_mode', 22, 47, TITLES[lab.mode], size=20, color=accent)
            ui.UI_TEXT('traffic_controls', 22, 79, '1 Traffic  2 Side  3 Red-light', size=15, color=WHITE)
            ui.UI_TEXT('traffic_controls2', 22, 103, 'SPACE Pause   R Repeat   A Auto', size=15, color=MUTED)
            ui.UI_TEXT('traffic_status', 22, 130, ('PAUSED' if lab.paused else 'RUNNING')+
                       '  |  AUTO '+('ON' if lab.auto else 'OFF'), size=15, color=MUTED)
            ui.UI_TEXT('traffic_signals', 22, 160, 'NS %s  /  EW %s' % (ns, ew), size=16, color=accent)
            ui.UI_TEXT('traffic_counts', 22, 186, 'Crossings %d   Crashes %d' %
                       (lab.crossings, lab.crashes), size=16, color=WHITE)
            if lab.mode == 1:
                status = 'Brake at red. Clear before green.'
                detail = 'All-red safety interval: 3 s'
            elif lab.impact_time is not None:
                status = 'IMPACT  %.0f km/h' % lab.impact_speed
                detail = 'Normal impulse: %.1f kN s' % (lab.impact_impulse/1000.0)
            elif lab.mode == 2:
                status = 'Stationary target / 79 km/h'
                detail = 'Offset impact transfers rotation'
            else:
                status = 'Green vs. red-light runner'
                detail = '47 km/h vs. 97 km/h'
            ui.UI_TEXT('traffic_experiment', 575, 20, status, size=20, color=accent)
            ui.UI_TEXT('traffic_detail', 575, 48, detail, size=16, color=MUTED)
            for i in range(4):
                text = ''
                color = MUTED
                if i < len(lab.cars):
                    car = lab.cars[i]
                    text = 'CAR %d   %3.0f km/h' % (i+1, car['body'].speed()*3.6)
                    color = car['color']
                ui.UI_TEXT('speed_'+str(i), 22, 455+i*26, text, size=18, color=color)
            ui.UI_TEXT('traffic_time', 575, 550, 'TIME  %.1f s' % lab.time, size=20, color=WHITE)
            ui.UI_TEXT('traffic_footer', 575, 578, 'Rigid-body impacts / frameCraftPhysics', size=14, color=MUTED)
        fc.RULE(update)
    fc.START_STANDALONE('traffic_lab')


if __name__ == '__main__':
    main()

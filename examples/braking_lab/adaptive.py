# -*- coding: utf-8 -*-
"""Adaptive Braking Lab: responsive copy of the original Braking Lab.

SPACE starts/repeats, P pauses, R resets. 1/2/3 select road surface.
LEFT/RIGHT speed, UP/DOWN reaction time, J/K mass, O/L obstacle distance,
F/G friction. Settings are locked during a run. Python 2 compatible.
"""
import math
import frameCraft as fc
import frameCraftGFX as gfx
import frameCraftUI as ui
import frameCraftPhysics as ph

W, H = 1100, 740
FORMATS = ((1920, 1080), (1366, 768), (1024, 768), (768, 1024), (390, 844))
CURRENT_VIEW = [None]
CURRENT_CANVAS = [None]


def responsive_layout(width, height):
    """Compute one adaptive viewport and control grid for the current canvas."""
    layout = ui.Layout(width, height, padding=max(3, min(width, height) // 90))
    portrait = layout.is_portrait()
    gap = max(3, min(10, min(width, height) // 80))
    if not portrait:
        header = layout.top(max(34, min(58, height // 12)))
        footer = layout.bottom(max(72, min(92, height // 9)))
        work = layout.remaining()
    else:
        header = layout.top(max(34, min(58, height // 12)))
        footer = layout.bottom(max(32, min(54, height // 12)))
        work = layout.remaining()
    control_h = max(28, min(58, height // 14))
    if portrait:
        control_area = (work[0], work[1] + work[3] - control_h, work[2], control_h)
        content = (work[0], work[1], work[2], max(1, work[3] - control_h - gap))
    else:
        control_area = footer
        content = work
    columns = min(6, max(1, (control_area[2] + gap) // (max(42, min(150, width // 7)) + gap)))
    rows = (6 + columns - 1) // columns
    controls = ui.Wrap(control_area, 6, max(42, min(150, width // 7)),
                       max(16, control_area[3] // rows), gap=gap)
    viewport = ui.Viewport(content, (0, 0, W, H))
    return {"width": width, "height": height, "header": header,
            "footer": footer, "content": content, "control_area": control_area,
            "controls": controls, "viewport": viewport, "portrait": portrait}


def transform_parts(parts, viewport):
    """Map logical top-left-anchored and entity-local GFX parts consistently."""
    transformed = []
    scale = viewport.scale
    origin_x, origin_y = viewport.content[0], viewport.content[1]
    for part in parts:
        item = dict(part)
        kind = item.get('t')
        absolute = item.get('anchor') == 'topleft'
        if kind == 'poly':
            item['pts'] = item.pop('pts', item.get('points', []))
        if kind == 'rect':
            if absolute:
                item['x'], item['y'] = origin_x + item['x'] * scale, origin_y + item['y'] * scale
            else:
                item['x'], item['y'] = item['x'] * scale, item['y'] * scale
            item['w'], item['h'] = item['w'] * scale, item['h'] * scale
        elif kind == 'circle':
            if absolute:
                item['x'], item['y'] = origin_x + item['x'] * scale, origin_y + item['y'] * scale
            else:
                item['x'], item['y'] = item['x'] * scale, item['y'] * scale
            item['r'] *= scale
        elif kind == 'line':
            if absolute:
                item['x1'], item['x2'] = origin_x + item['x1'] * scale, origin_x + item['x2'] * scale
                item['y1'], item['y2'] = origin_y + item['y1'] * scale, origin_y + item['y2'] * scale
            else:
                item['x1'], item['x2'] = item['x1'] * scale, item['x2'] * scale
                item['y1'], item['y2'] = item['y1'] * scale, item['y2'] * scale
        elif kind == 'poly':
            if absolute:
                item['pts'] = [(origin_x + p[0] * scale, origin_y + p[1] * scale) for p in item['pts']]
            else:
                item['pts'] = [(p[0] * scale, p[1] * scale) for p in item['pts']]
        if 'width' in item:
            item['width'] = max(1, int(item['width'] * scale))
        transformed.append(item)
    return transformed
G = 9.81
SCALE = 14.0
ROAD_Y = 350
LENGTH, WIDTH = 4.4, 1.85
TARGET_MASS = 1500.0
BG = (13, 19, 30)
PANEL, BORDER = (22, 32, 46), (49, 67, 83)
WHITE, MUTED = (235, 242, 249), (150, 169, 188)
CYAN, AMBER = (55, 220, 213), (255, 190, 86)
RED, GREEN = (245, 75, 90), (70, 220, 135)
SURFACES = (('DRY', .80), ('WET', .45), ('ICE', .12))
ROAD_COLORS = ((61, 70, 82), (48, 65, 81), (83, 106, 125))


def clamp(value, lo, hi):
    return max(lo, min(hi, value))


class Lab(object):
    def __init__(self):
        self.speed = 80.0  # km/h
        self.reaction = 1.0
        self.mass = 1400.0
        self.gap = 45.0  # front bumper to rear bumper, at hazard signal
        self.surface = 0
        self.mu = SURFACES[0][1]
        self.reset()

    def prediction(self):
        v = self.speed / 3.6
        return v*self.reaction, v*v/(2.0*self.mu*G)

    def reset(self):
        self.world = ph.World(gravity=(0, 0), fixed_dt=1.0/120, max_steps=8)
        self.car = self.world.add('car', ph.Box(size=(LENGTH, WIDTH), position=(-LENGTH/2, 0),
            mass=self.mass, fixed_rotation=False, restitution=.12, friction=.55, angular_damping=1.6))
        # A stopped vehicle, slightly offset to allow an off-centre impact.
        self.target = self.world.add('target', ph.Box(size=(LENGTH, WIDTH), position=(self.gap+LENGTH/2, .48),
            mass=TARGET_MASS, fixed_rotation=False, restitution=.12, friction=.55, angular_damping=1.6))
        self.phase = 'READY'
        self.paused = False
        self.time = 0.0
        self.distance = 0.0
        self.react_actual = self.brake_actual = 0.0
        self.impact_speed = None
        self.impulse = None
        self.crash_time = 0.0
        self.camera = -6.0
        self.trails = []
        self.trail_last = None
        self.camera_at_impact = None
        self.impact_position = None

    def editable(self):
        return self.phase in ('READY', 'STOPPED', 'CRASHED')

    def start(self):
        self.reset()
        self.phase = 'REACTION' if self.reaction > 0 else 'BRAKING'
        self.car.set_velocity((self.speed/3.6, 0))

    def approach(self, t):
        """Exact piecewise solution; no frame-rate-dependent stopping distance."""
        v0 = self.speed/3.6
        a = self.mu*G
        rt = min(t, self.reaction)
        bt = clamp(t-self.reaction, 0.0, v0/a)
        r = v0*rt
        b = v0*bt - .5*a*bt*bt
        return r, b, max(0.0, v0-a*bt)

    def impact_time(self):
        """Exact first bumper contact, even during the reaction phase."""
        v0 = self.speed/3.6
        r, b = self.prediction()
        if self.gap >= r+b-1e-9:
            return None
        if self.gap <= r:
            return self.gap/v0
        d = self.gap-r
        vi = math.sqrt(max(0.0, v0*v0-2*self.mu*G*d))
        return self.reaction+2*d/(v0+vi)

    def screen(self, x, y):
        return 34+(x-self.camera)*SCALE, ROAD_Y-y*SCALE

    def collide(self, speed):
        """Hand over to the rigid-body engine at first contact, not after overshoot."""
        self.phase = 'IMPACT'
        self.impact_speed = speed*3.6
        self.car.set_position((self.gap-LENGTH/2, 0))
        self.car.set_velocity((speed, 0))
        self.camera = max(-6.0, self.gap-27.0)
        self.camera_at_impact = self.camera
        self.impact_position = (self.gap, .24)
        # The next fixed step creates the contact and applies the engine impulse.
        self.world.tick()
        if self.world.contact_info:
            contact = self.world.contact_info[0]
            self.impulse = contact.normal_impulse
            self.impact_position = contact.point
        point = self.screen(*self.impact_position)
        intensity = clamp(speed/14.0, .35, 1.6)
        gfx.effect('sparks', point, intensity=intensity, duration=.55)
        gfx.effect('dust', point, intensity=intensity*.7, duration=.8)
        if speed >= 8:
            gfx.effect('debris', point, intensity=intensity*.65, duration=1.1)
            gfx.effect('smoke', point, intensity=intensity*.7, duration=1.5)
        if speed >= 14:
            gfx.effect('explosion', point, intensity=intensity*.75, duration=.55)

    def update_camera(self):
        if self.phase in ('IMPACT', 'CRASHED'):
            if self.crash_time < 1.5:
                self.camera = self.camera_at_impact
            else:
                self.camera = max(-6.0, (self.car.x+self.target.x)*.5-27.0)
        else:
            self.camera = max(-6.0, self.car.x-24.0)

    def tick(self, dt):
        if self.paused or self.editable():
            return
        if self.phase == 'IMPACT':
            # After the impulse, model road sliding as a speed-reducing friction force.
            # Do not constrain the cars to their original lane or prescribe their rotation.
            def sliding(world):
                for body in (self.car, self.target):
                    speed = body.speed()
                    if speed > 0:
                        ratio = max(0.0, 1.0-.65*self.mu*G*world.fixed_dt/speed)
                        body.set_velocity((body.vx*ratio, body.vy*ratio))
            self.world.step(dt, sliding)
            self.crash_time += dt
            self.add_trail()
            if all(b.speed() < .08 and abs(b.angular_velocity) < 2 for b in (self.car,self.target)):
                for b in (self.car,self.target):
                    b.set_velocity((0,0)); b.set_angular_velocity(0)
                self.phase = 'CRASHED'
            self.update_camera()
            return
        end = self.reaction + self.speed/3.6/(self.mu*G)
        hit = self.impact_time()
        event = hit if hit is not None else end
        self.time = min(event, self.time+dt)
        r, b, speed = self.approach(self.time)
        self.react_actual, self.brake_actual = r, b
        self.distance = r+b
        self.car.set_position((self.distance-LENGTH/2, 0))
        self.car.set_velocity((speed,0))
        self.phase = 'REACTION' if self.time < self.reaction else 'BRAKING'
        if self.phase == 'BRAKING':
            self.add_trail()
        if self.time >= event:
            if hit is None:
                self.car.set_velocity((0,0))
                self.phase = 'STOPPED'
            else:
                self.distance = self.gap
                self.collide(speed)
        self.update_camera()

    def add_trail(self):
        body = self.car
        a = math.radians(body.angle)
        c, s = math.cos(a), math.sin(a)
        points = [(body.x-1.3*c-y*s, body.y-1.3*s+y*c) for y in (-.68,.68)]
        if self.trail_last is not None:
            if math.hypot(points[0][0]-self.trail_last[0][0], points[0][1]-self.trail_last[0][1]) < .16:
                return
            for p,q in zip(self.trail_last,points):
                self.trails.append((p,q))
            self.trails = self.trails[-160:]
        self.trail_last = points


def rect(parts,x,y,w,h,fill,outline=None,z=0):
    parts.append(gfx.P_RECT(x,y,w,h,fill=fill,outline=outline,width=1,anchor='topleft',z=z))


def line(parts,x,y,x2,y2,color,width=1,z=2):
    parts.append(gfx.P_LINE(x,y,x2,y2,color=color,width=width,z=z))


def circle(parts,x,y,r,fill,z=3):
    parts.append(gfx.P_CIRCLE(x,y,r,fill=fill,z=z))


def text(name,x,y,value,size=16,color=WHITE):
    view = CURRENT_VIEW[0]
    viewport = view['viewport'] if view is not None else None
    ui.UI_TEXT('brake_'+name,int(x),int(y),str(value),size=size,color=color)


def draw_car(parts, lab, body, color, braking, damaged):
    cx,cy=lab.screen(body.x,body.y)
    if not (69 < cx < W-69 and 260 < cy < 444):
        return
    a=math.radians(body.angle); c,s=math.cos(a),math.sin(a)
    l,w=LENGTH/2,WIDTH/2
    def poly(pts,fill,z):
        points=[(cx+SCALE*(x*c-y*s),cy-SCALE*(x*s+y*c)) for x,y in pts]
        parts.append(gfx.P_POLY(points,fill=fill,z=z))
    def box(x,y,dx,dy,fill,z):
        poly([(x,y),(x+dx,y),(x+dx,y+dy),(x,y+dy)],fill,z)
    paint=(104,112,124) if damaged else color
    for x in (-1.6, .9):
        for y in (-w,w-.25):
            box(x,y,.65,.25,(16,21,28),5)
    poly([(-l,-.65),(-1.85,-w),(1.72,-w),(l,-.58),(l,.58),(1.72,w),(-1.85,w),(-l,.65)],paint,6)
    box(-1.15,-.67,2.4,1.34,(26,42,58),7)
    box(-.67,-.59,1.25,1.18,paint,8)
    box(.65,-.55,.46,1.1,(133,183,203),8)
    box(-1.04,-.55,.29,1.1,(89,131,150),8)
    for y in (-.66,.35):
        box(1.95,y,.19,.30,(255,245,190),9)
        box(-2.10,y,.20,.30,RED if braking or damaged else (156,53,60),9)
    if damaged:
        poly([(1.1,-.60),(1.8,-.25),(1.3,.24),(1.9,.55),(1.7,-.65)],(66,72,81),9)


def draw(canvas,lab):
    view = CURRENT_VIEW[0]
    viewport = view['viewport'] if view is not None else None
    transform = viewport.to_screen if viewport is not None else (lambda x, y: (x, y))
    scale = viewport.scale if viewport is not None else 1.0
    parts=[]
    # Header cards and separate simulation / measurement areas.
    for x,w in ((24,245),(279,245),(534,245),(789,287)):
        rect(parts,x,128,w,91,PANEL,BORDER)
    rect(parts,24,235,1052,219,PANEL,BORDER)
    rect(parts,24,466,1052,174,PANEL,BORDER)
    rect(parts,34,282,1032,132,ROAD_COLORS[lab.surface],z=1)
    for y in (282,414):
        line(parts,34,y,1066,y,(178,195,205),3,2)
    # Scrolling lane marks and metre scale use the same world transformation as the cars.
    first=int(math.floor(lab.camera/5.0))*5
    for m in range(first,first+85,5):
        x,y=lab.screen(m,0)
        if 35 <= x <= 1064:
            line(parts,x,402,x,410,MUTED,1,2)
        if 35 <= x and x+32 <= 1065:
            rect(parts,x,375,32,3,(190,205,216),z=2)
    if lab.surface == 1:
        for i in range(19):
            x=49+i*53
            line(parts,x,289+(i%3)*15,x+12,287+(i%3)*15,(93,119,139),1,2)
    elif lab.surface == 2:
        for i in range(18):
            x=51+i*56
            line(parts,x,302+(i%4)*19,x+16,298+(i%4)*19,(125,153,170),2,2)
    for p,q in lab.trails:
        x,y=lab.screen(*p); x2,y2=lab.screen(*q)
        if 35 <= x <= 1065 and 35 <= x2 <= 1065 and 283 <= y <= 413 and 283 <= y2 <= 413:
            line(parts,x,y,x2,y2,(31,39,48),3,3)
    hx,_=lab.screen(lab.gap,0)
    if 50 < hx < 1047:
        # This is the original hazard position, not a second solid obstacle.
        line(parts,hx,278,hx,413,RED,2,3)
        parts.append(gfx.P_POLY([(hx-9,270),(hx+9,270),(hx,282)],fill=RED,z=4))
    draw_car(parts,lab,lab.target,AMBER,True,lab.impact_speed is not None)
    draw_car(parts,lab,lab.car,CYAN,lab.phase=='BRAKING',lab.impact_speed is not None)
    # Shared distance axis: predicted free-road stop vs measured travel to stop/contact.
    pr,pb=lab.prediction(); total=pr+pb
    axis_max=max(10.0,lab.gap,total)*1.12
    x0,x1=229,1039
    def dx(m): return x0+(x1-x0)*m/axis_max
    for y in (536,574):
        rect(parts,x0,y,x1-x0,15,(40,53,68),z=1)
    for y,r,b in ((536,pr,pb),(574,lab.react_actual,lab.brake_actual)):
        if r>0: rect(parts,x0,y,dx(r)-x0,15,AMBER,z=3)
        if b>0: rect(parts,dx(r),y,dx(r+b)-dx(r),15,CYAN,z=3)
    hx2=dx(lab.gap)
    line(parts,hx2,524,hx2,601,RED,2,4)
    parts.append(gfx.P_POLY([(hx2-5,523),(hx2+5,523),(hx2,531)],fill=RED,z=5))
    for i in range(5):
        xx=x0+(x1-x0)*i/4.0
        line(parts,xx,602,xx,608,MUTED,1,2)
        text('tick'+str(i),xx-8,612,'%.0f m'%(axis_max*i/4.0),13,MUTED)
    rect(parts,553,487,14,10,AMBER,z=3)
    rect(parts,692,487,14,10,CYAN,z=3)
    rect(parts,820,487,14,10,RED,z=3)
    gfx.set_gfx(canvas,transform_parts(parts,viewport) if viewport is not None else parts)
    # All labels are UI overlays, deliberately outside the moving road geometry.
    text('title',24,14,'BRAKING LAB  /  STOPPING DISTANCE',29,CYAN)
    text('subtitle',24,51,'Reaction. Brake. Survive.',17,MUTED)
    phase='PAUSED' if lab.paused else lab.phase
    color=RED if lab.impact_speed is not None else (AMBER if lab.phase=='REACTION' else GREEN if lab.phase=='STOPPED' else CYAN)
    text('status',780,18,phase,25,color)
    text('time',780,54,'TIME  %.2f s'%(lab.time+lab.crash_time),16,MUTED)
    text('speed_label',38,138,'INITIAL SPEED  [LEFT / RIGHT]',14,MUTED)
    text('speed',38,163,'%.0f km/h'%lab.speed,26,WHITE)
    text('react_label',293,138,'REACTION TIME  [UP / DOWN]',14,MUTED)
    text('reaction',293,163,'%.2f s'%lab.reaction,26,AMBER)
    text('mass_label',548,138,'VEHICLE MASS  [J / K]',14,MUTED)
    text('mass',548,163,'%.0f kg'%lab.mass,26,WHITE)
    text('gap_label',803,138,'HAZARD DISTANCE  [O / L]',14,MUTED)
    text('gap',803,163,'%.0f m'%lab.gap,26,WHITE)
    text('surface',38,197,'%s ROAD  |  mu = %.2f  [F / G]'%(SURFACES[lab.surface][0],lab.mu),15,GREEN if lab.surface==0 else AMBER)
    text('decel',548,197,'BRAKING DECELERATION  %.2f m/s^2'%(lab.mu*G),15,MUTED)
    text('road_title',38,243,'LIVE ROAD  /  1 m = %d px'%SCALE,15,MUTED)
    if lab.phase=='READY':
        info='SPACE to trigger hazard and start'
    elif lab.phase=='REACTION':
        info='HAZARD!  Driver has not reacted yet'
    elif lab.phase=='BRAKING':
        info='BRAKING  /  friction reduces speed'
    elif lab.phase=='STOPPED':
        info='SAFE STOP  /  %.1f m clearance'%max(0,lab.gap-lab.distance)
    else:
        info='IMPACT %.1f km/h  /  %s'%(lab.impact_speed, '%.1f kN s impulse'%(lab.impulse/1000.0) if lab.impulse is not None else 'rigid-body collision')
    text('road_status',437,243,info,17,color)
    remaining=max(0.0,lab.gap-lab.distance)
    text('current',38,423,'CAR  %.1f km/h'%(lab.car.speed()*3.6),20,WHITE)
    text('target',314,423,'TARGET  %.1f km/h'%(lab.target.speed()*3.6),17,AMBER)
    text('remaining',610,423,'DISTANCE TO HAZARD  %.1f m'%remaining,17,MUTED)
    text('measurement',38,480,'DISTANCE COMPARISON',22,WHITE)
    text('legend1',573,480,'Reaction',15,MUTED)
    text('legend2',712,480,'Braking',15,MUTED)
    text('legend3',840,480,'Hazard',15,MUTED)
    text('theory',38,524,'PREDICTED  %.1f m'%total,17,WHITE)
    text('theory_detail',38,546,'%.1f + %.1f m'%(pr,pb),14,MUTED)
    text('actual',38,568,('TO IMPACT' if lab.impact_speed is not None else 'TRAVELLED')+'  %.1f m'%lab.distance,17,WHITE)
    text('actual_detail',38,590,'%.1f + %.1f m'%(lab.react_actual,lab.brake_actual),14,MUTED)
    text('lesson',24,649,'Ideal model: reaction = v*t   |   braking = v^2/(2*mu*g)   |   mass cancels before impact.',16,MUTED)
    text('footer',24,718,'Settings apply before a run. Collision uses rigid bodies; effects are illustrative.',14,MUTED)


def adaptive_draw(canvas, lab):
    """Retain core HUD and add a compact header where viewport scale is small."""
    view = CURRENT_VIEW[0]
    viewport = view['viewport']
    draw(canvas, lab)
    if viewport.scale < 0.72:
        header = view['header']
        size = max(9, min(24, int(min(view['width'] / 40.0, view['height'] / 30.0))))
        ui.UI_TEXT('adaptive_title', header[0] + 5, header[1] + 3,
                   'BRAKING LAB', size=size, color=CYAN)
        ui.UI_TEXT('adaptive_run', header[0] + header[2] // 2, header[1] + 3,
                   '%s  %.0f km/h  %.1f m' % (lab.phase, lab.speed, lab.distance),
                   size=max(9, size - 1), color=WHITE, anchor='top')


def main():
    fc.GAME('frameCraft | Adaptive Braking Lab',window=(W,H),fps=60,background=BG)
    fc.SCENE('braking_lab')

    @fc.SCENE_BUILD('braking_lab')
    def build(ctx):
        size = getattr(ctx, 'window', (W, H))
        CURRENT_VIEW[0] = responsive_layout(int(size[0]), int(size[1]))
        lab=Lab()
        canvas=fc.ENTITY('braking_dashboard',(0,0))
        CURRENT_CANVAS[0] = canvas
        button_defs=(('dry',['1'],'1 Dry'),('wet',['2'],'2 Wet'),('ice',['3'],'3 Ice'),
                     ('start',['space'],'Start'),('pause',['p'],'Pause'),('reset',['r'],'Reset'))
        for area, definition in zip(CURRENT_VIEW[0]['controls'], button_defs):
            name,keys,label = definition
            fc.BIND(name,keys)
            fc.VBUTTON('brake_'+name,name,area,label)
        for name,keys in (('slower',['left']),('faster',['right']),('react_down',['down']),('react_up',['up']),
                          ('mass_down',['j']),('mass_up',['k']),('gap_down',['o']),('gap_up',['l']),
                          ('mu_down',['f']),('mu_up',['g'])):
            fc.BIND(name,keys)

        def update(frame):
            if frame.pressed('reset'):
                lab.reset()
            if lab.editable():
                old=(lab.speed,lab.reaction,lab.mass,lab.gap,lab.surface,lab.mu)
                for name,idx in (('dry',0),('wet',1),('ice',2)):
                    if frame.pressed(name):
                        lab.surface=idx; lab.mu=SURFACES[idx][1]
                if frame.pressed('slower'): lab.speed=clamp(lab.speed-10,20,130)
                if frame.pressed('faster'): lab.speed=clamp(lab.speed+10,20,130)
                if frame.pressed('react_down'): lab.reaction=clamp(lab.reaction-.25,0,2.5)
                if frame.pressed('react_up'): lab.reaction=clamp(lab.reaction+.25,0,2.5)
                if frame.pressed('mass_down'): lab.mass=clamp(lab.mass-100,700,2400)
                if frame.pressed('mass_up'): lab.mass=clamp(lab.mass+100,700,2400)
                if frame.pressed('gap_down'): lab.gap=clamp(lab.gap-5,15,120)
                if frame.pressed('gap_up'): lab.gap=clamp(lab.gap+5,15,120)
                if frame.pressed('mu_down'): lab.mu=round(clamp(lab.mu-.05,.05,1.0),2)
                if frame.pressed('mu_up'): lab.mu=round(clamp(lab.mu+.05,.05,1.0),2)
                if old!=(lab.speed,lab.reaction,lab.mass,lab.gap,lab.surface,lab.mu):
                    lab.reset()
                if frame.pressed('start'):
                    lab.start()
            elif frame.pressed('pause'):
                lab.paused=not lab.paused
            lab.tick(clamp(frame.dt,0,.05))
            adaptive_draw(canvas,lab)

        fc.RULE(update)

    fc.START_STANDALONE('braking_lab')


if __name__ == '__main__':
    main()

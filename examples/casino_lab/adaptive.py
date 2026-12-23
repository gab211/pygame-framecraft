# -*- coding: utf-8 -*-
"""Adaptive Casino Lab / Probability Studio, copied from the original example.

1/2/3 or LEFT/RIGHT: experiment; SPACE: animated trial; A: auto;
B/N: 100/1000 trials; R: reset; S: seed; UP/DOWN: P(heads).
All outcomes come from frameCraftSim. Animations never consume random numbers.
No stakes, money or betting. Python 2 compatible syntax.
"""
import math
import frameCraft as fc
import frameCraftGFX as gfx
import frameCraftUI as ui
import frameCraftSim as sim

W, H = 1100, 740
FORMATS = ((1920, 1080), (1366, 768), (1024, 768), (768, 1024), (390, 844))
CURRENT_LAYOUT = [None]
CURRENT_CANVAS = [None]


def responsive_layout(width, height):
    """Single responsive arrangement for all reference aspect ratios."""
    layout = ui.Layout(width, height, padding=max(3, min(width, height) // 90))
    header = layout.top(max(34, min(58, height // 12)))
    footer = layout.bottom(max(32, min(54, height // 12)))
    body = layout.remaining()
    portrait = layout.is_portrait()
    gap = max(3, min(12, min(width, height) // 80))
    if portrait:
        stage_h = max(170, body[3] * 44 // 100)
        stage = (body[0], body[1], body[2], min(stage_h, body[3]))
        charts = (body[0], stage[1] + stage[3] + gap, body[2],
                  max(0, body[3] - stage[3] - gap))
        panels = [stage, charts]
    else:
        left_w = body[2] * 47 // 100
        panels = [(body[0], body[1], left_w, body[3]),
                  (body[0] + left_w + gap, body[1], max(0, body[2] - left_w - gap), body[3])]
    min_control = max(30, min(150, width // 9))
    cols = min(9, max(1, (footer[2] + gap) // (min_control + gap)))
    rows = (9 + cols - 1) // cols
    control_h = max(30, min(max(30, footer[3]), max(30, (height - header[1] - header[3]) // 4)))
    control_area = (footer[0], height - control_h - max(2, gap), footer[2], control_h)
    controls = ui.Wrap(control_area, 9, min_control,
                       max(1, (control_h - gap * (rows - 1)) // rows), gap=gap)
    return {"width": width, "height": height, "header": header,
            "footer": footer, "body": body, "panels": panels, "control_area": control_area,
            "controls": controls, "portrait": portrait, "gap": gap}


def transform_parts(parts, viewport):
    """Return GFX primitives mapped from the logical scene through Viewport."""
    transformed = []
    scale = viewport.scale
    origin_x, origin_y = viewport.content[0], viewport.content[1]
    for part in parts:
        item = dict(part)
        kind = item.get('t')
        if kind == 'poly':
            item['pts'] = item.pop('pts', item.get('points', []))
        if kind == 'rect':
            if item.get('anchor') == 'topleft':
                item['x'], item['y'] = origin_x + item['x'] * scale, origin_y + item['y'] * scale
            else:
                item['x'], item['y'] = item['x'] * scale, item['y'] * scale
            item['w'], item['h'] = item['w'] * scale, item['h'] * scale
        elif kind == 'circle':
            if item.get('anchor') == 'topleft':
                item['x'], item['y'] = origin_x + item['x'] * scale, origin_y + item['y'] * scale
            else:
                item['x'], item['y'] = item['x'] * scale, item['y'] * scale
            item['r'] *= scale
        elif kind == 'line':
            if item.get('anchor') == 'topleft':
                item['x1'], item['x2'] = origin_x + item['x1'] * scale, origin_x + item['x2'] * scale
                item['y1'], item['y2'] = origin_y + item['y1'] * scale, origin_y + item['y2'] * scale
            else:
                item['x1'], item['x2'] = item['x1'] * scale, item['x2'] * scale
                item['y1'], item['y2'] = item['y1'] * scale, item['y2'] * scale
        elif kind == 'poly':
            if item.get('anchor') == 'topleft':
                item['pts'] = [(origin_x + p[0] * scale, origin_y + p[1] * scale) for p in item['pts']]
            else:
                item['pts'] = [(p[0] * scale, p[1] * scale) for p in item['pts']]
        elif kind == 'text':
            if item.get('anchor') == 'topleft':
                item['x'], item['y'] = origin_x + item['x'] * scale, origin_y + item['y'] * scale
            else:
                item['x'], item['y'] = item['x'] * scale, item['y'] * scale
            item['size'] = max(8, int(item.get('size', 16) * scale))
        if 'width' in item:
            item['width'] = max(1, int(item['width'] * scale))
        transformed.append(item)
    return transformed


def responsive_text(name, x, y, value, size, color, viewport, anchor='topleft'):
    position = viewport.to_screen(x, y)
    return ui.UI_TEXT(name, int(position[0]), int(position[1]), value,
                      size=max(8, int(size * viewport.scale)), color=color, anchor=anchor)
BG = (13, 19, 30)
PANEL = (22, 32, 46)
BORDER = (49, 67, 83)
FELT = (23, 69, 60)
FELT_EDGE = (48, 101, 87)
WHITE = (235, 242, 249)
MUTED = (150, 169, 188)
CYAN = (55, 220, 213)
AMBER = (255, 190, 86)
RED = (226, 70, 87)
GREEN = (59, 190, 125)
BLACK = (34, 41, 52)
TAU = 2.0 * math.pi
SEEDS = (7, 42, 2026, 12345)
NAMES = ('DICE LAB', 'COIN LAB', 'ROULETTE LAB')
DURATIONS = (1.15, .95, 2.8)
# Standard European wheel, clockwise from zero.
WHEEL = (0, 32, 15, 19, 4, 21, 2, 25, 17, 34, 6, 27, 13, 36, 11,
         30, 8, 23, 10, 5, 24, 16, 33, 1, 20, 14, 31, 9, 22, 18,
         29, 7, 28, 12, 35, 3, 26)
RED_NUMBERS = (1, 3, 5, 7, 9, 12, 14, 16, 18, 19, 21, 23, 25, 27, 30, 32, 34, 36)
PIPS = {1: [(0, 0)], 2: [(-1, -1), (1, 1)],
        3: [(-1, -1), (0, 0), (1, 1)],
        4: [(-1, -1), (1, -1), (-1, 1), (1, 1)],
        5: [(-1, -1), (1, -1), (0, 0), (-1, 1), (1, 1)],
        6: [(-1, -1), (1, -1), (-1, 0), (1, 0), (-1, 1), (1, 1)]}


def roulette_color(number):
    return 'Green' if number == 0 else ('Red' if number in RED_NUMBERS else 'Black')


def new_model(seed):
    return sim.Simulation({'schemaVersion': '0.1', 'seed': seed, 'objects': []})


def new_state(mode, seed_index=0, coin_p=.5):
    return {'mode': mode, 'seed_index': seed_index, 'coin_p': coin_p,
            'model': new_model(SEEDS[seed_index]), 'n': 0, 'last': None,
            'pending': None, 'elapsed': 0.0, 'auto': False, 'wait': 0.0,
            'wheel_angle': 0.0, 'wheel_start': 0.0, 'wheel_end': 0.0,
            'history': [], 'stride': 1, 'focus_hits': 0, 'note': ''}


def sample(s):
    m = s['model']
    if s['mode'] == 0:
        a, b = m.random_int(1, 6), m.random_int(1, 6)
        return a, b
    if s['mode'] == 1:
        return 'Heads' if m.random_float() < s['coin_p'] else 'Tails'
    return m.random_int(0, 36)


def record(s, result):
    mode, m = s['mode'], s['model']
    key = sum(result) if mode == 0 else (result if mode == 1 else roulette_color(result))
    m.count_result('outcomes', key)
    if mode == 2:
        m.count_result('numbers', result)
    focus = (key == 7) if mode == 0 else ((key == 'Heads') if mode == 1 else (key == 'Red'))
    s['n'] += 1
    s['focus_hits'] += int(focus)
    s['last'] = result
    # Bounded history, progressively thinned as sample size grows.
    if s['n'] == 1 or s['n'] % s['stride'] == 0:
        s['history'].append((s['n'], s['focus_hits'] / float(s['n'])))
        if len(s['history']) > 120:
            s['stride'] *= 2
            s['history'] = [p for p in s['history'] if p[0] == 1 or p[0] % s['stride'] == 0]


def target_angle(number):
    return -math.pi / 2.0 - WHEEL.index(number) * TAU / len(WHEEL)


def begin(s):
    if s['pending'] is not None:
        return
    s['pending'] = sample(s)
    s['elapsed'] = 0.0
    s['note'] = ''
    if s['mode'] == 2:
        s['wheel_start'] = s['wheel_angle']
        s['wheel_end'] = s['wheel_start'] + 2 * TAU + (target_angle(s['pending']) - s['wheel_start']) % TAU


def finish(s):
    result = s['pending']
    if result is None:
        return
    if s['mode'] == 2:
        s['wheel_angle'] = s['wheel_end'] % TAU
    record(s, result)
    s['pending'] = None
    s['elapsed'] = 0.0
    s['wait'] = .32


def batch(s, amount):
    s['auto'] = False
    finish(s)  # A pending animated trial is committed exactly once.
    for unused in range(amount):
        record(s, sample(s))
    if s['mode'] == 2:
        s['wheel_angle'] = target_angle(s['last']) % TAU
    s['note'] = '+%d trials completed' % amount


def advance(s, dt):
    if s['pending'] is not None:
        s['elapsed'] += dt
        if s['elapsed'] >= DURATIONS[s['mode']]:
            finish(s)
    elif s['auto']:
        s['wait'] = max(0.0, s['wait'] - dt)
        if s['wait'] <= 0:
            begin(s)


def progress(s):
    return min(1.0, s['elapsed'] / DURATIONS[s['mode']]) if s['pending'] is not None else 1.0


# Drawing helpers: a single entity at (0,0) owns all current-view primitives.
# Rectangles explicitly use top-left anchors, circles use centre coordinates.
def rect(parts, x, y, w, h, color, outline=None, z=0):
    parts.append(gfx.P_RECT(x, y, w, h, fill=color, outline=outline,
                            width=1, anchor='topleft', z=z))


def circle(parts, x, y, r, color, outline=None, width=1, z=2):
    parts.append(gfx.P_CIRCLE(x, y, r, fill=color, outline=outline, width=width, z=z))


def line(parts, x1, y1, x2, y2, color, width=1, z=2):
    parts.append(gfx.P_LINE(x1, y1, x2, y2, color=color, width=width, z=z))


def poly(parts, points, color, outline=None, width=1, z=2):
    parts.append(gfx.P_POLY(points, fill=color, outline=outline, width=width, z=z))


def text(parts, x, y, value, size=16, color=WHITE, z=8):
    parts.append(gfx.P_TEXT(x, y, str(value), size=size, color=color, z=z))


def ellipse(parts, x, y, rx, ry, color, outline=None, z=2):
    points = [(x + rx * math.cos(i * TAU / 40), y + ry * math.sin(i * TAU / 40)) for i in range(40)]
    poly(parts, points, color, outline, 2, z)


def die(parts, x, y, value, angle, scale=1.0):
    c, sn = math.cos(angle), math.sin(angle)
    def p(a, b):
        return x + scale * (a*c-b*sn), y + scale * (a*sn+b*c)
    # Chamfered corners, dark drop shadow and a light ivory face.
    corners = [(-43,-49),(43,-49),(49,-43),(49,43),(43,49),(-43,49),(-49,43),(-49,-43)]
    pts = [p(a,b) for a,b in corners]
    poly(parts, [(a+5,b+8) for a,b in pts], (12, 39, 36), z=3)
    poly(parts, pts, (240, 244, 241), (166, 189, 181), 2, 4)
    for a,b in PIPS[value]:
        px,py = p(a*27,b*27)
        circle(parts, px, py, max(2, 7*scale), (25, 42, 49), z=5)


def dice_view(parts, s):
    p = progress(s)
    active = s['pending'] is not None
    result = s['pending'] if active else s['last']
    for i, cx in enumerate((171, 370)):
        q = min(1.0, p * (1.13 if i == 0 else 1.0))
        if active and q < 1:
            bounce = abs(math.sin(q*math.pi*3)) * (1-q)*60
            x = cx + (1-q)*math.sin(q*7+i)*35
            y = 365-bounce
            angle = (1-q)*math.sin(q*13+i)*1.1 + (i*2-1)*.12
            value = (int(q*22+i*3) % 6)+1 if q < .82 else result[i]
        else:
            x,y,angle = cx,365,(i*2-1)*.12
            value = result[i] if result is not None else 1
        ellipse(parts, cx, 423, 55, 10, (15, 49, 43), z=2)
        die(parts,x,y,value,angle)
    if active:
        text(parts,270,483,'Rolling...',24,AMBER)
    elif result is not None:
        text(parts,270,483,'%d + %d = %d' % (result[0],result[1],sum(result)),34,WHITE)
    else:
        text(parts,270,483,'Ready to roll',26,WHITE)
    text(parts,270,530,'36 equally likely pairs',18,(173,211,198))
    text(parts,270,555,'Which sum occurs most often?',16,(173,211,198))


def coin_view(parts, s):
    p = progress(s)
    active = s['pending'] is not None
    if active:
        y = 375 - 118 * math.sin(math.pi*p)
        flip = math.cos(8*math.pi*p)
        side = s['pending'] if p > .82 else ('Heads' if flip >= 0 else 'Tails')
        squash = max(.08,abs(flip))
    else:
        y, squash, side = 375,1.0,s['last'] or 'Heads'
    ellipse(parts,270,439,77,12,(13,45,38),z=2)
    ellipse(parts,270,y+7,83,83*squash,(161,108,32),z=3)
    ellipse(parts,270,y,83,83*squash,(235,178,63),(255,224,145),4)
    ellipse(parts,270,y,67,67*squash,(194,137,40),(255,219,129),5)
    if squash > .38:
        text(parts,270,y,'H' if side == 'Heads' else 'T',int(62*squash), (255,239,196))
    text(parts,270,483,'Flipping...' if active else (s['last'].upper() if s['last'] else 'Ready to toss'),28,AMBER if active else WHITE)
    text(parts,270,530,'P(Heads) = %.0f%%' % (s['coin_p']*100),23,WHITE)
    text(parts,270,557,'UP / DOWN  changes probability by 5%',15,(173,211,198))


def roulette_view(parts, s):
    cx,cy,r = 270,366,151
    active = s['pending'] is not None
    p = progress(s)
    easing = 1-(1-p)**3
    angle = (s['wheel_start']+(s['wheel_end']-s['wheel_start'])*easing) if active else s['wheel_angle']
    circle(parts,cx,cy,r+18,(91,58,39),(206,167,100),3,2)
    circle(parts,cx,cy,r+7,(23,32,41),(241,196,113),2,3)
    step = TAU/37.0
    for i,number in enumerate(WHEEL):
        mid = angle+i*step
        lo,hi = mid-step/2,mid+step/2
        col = GREEN if number == 0 else (RED if number in RED_NUMBERS else BLACK)
        outer = [(cx+r*math.cos(lo+(hi-lo)*j/4.0),cy+r*math.sin(lo+(hi-lo)*j/4.0)) for j in range(5)]
        inner = [(cx+65*math.cos(lo+(hi-lo)*j/4.0),cy+65*math.sin(lo+(hi-lo)*j/4.0)) for j in range(4,-1,-1)]
        poly(parts,outer+inner,col,(190,166,123),1,4)
        text(parts,cx+136*math.cos(mid),cy+136*math.sin(mid),number,12,WHITE,6)
    circle(parts,cx,cy,62,(21,76,61),(222,174,90),3,5)
    circle(parts,cx,cy,15,(224,178,85),(255,223,159),2,6)
    for i in range(4):
        a=angle+i*math.pi/2
        line(parts,cx,cy,cx+48*math.cos(a),cy+48*math.sin(a),(214,167,84),4,6)
    # The final selected pocket is exactly under the fixed pointer.
    poly(parts,[(cx-10,cy-r-26),(cx+10,cy-r-26),(cx,cy-r+1)],AMBER,z=9)
    if active or s['last'] is not None:
        ba = -math.pi/2 - 3*TAU*(1-p)**1.55 if active else -math.pi/2
        br = 158-49*p if active else 109
        bx,by = cx+br*math.cos(ba),cy+br*math.sin(ba)
        circle(parts,bx+2,by+3,7,(23,29,32),z=8)
        circle(parts,bx,by,7,WHITE,(207,211,216),1,9)
    if active:
        result_text = 'Spinning...'
    elif s['last'] is None:
        result_text = 'Ready to spin'
    else:
        result_text = '%d / %s' % (s['last'],roulette_color(s['last']).upper())
    text(parts,270,558,result_text,27,AMBER if active else WHITE)
    text(parts,270,588,'37 pockets  |  each number: 1/37 (2.70%)',16,(173,211,198))
    if s['last'] is not None and not active:
        n = s['model'].statistic('numbers')['frequencies'].get(s['last'],0)
        text(parts,270,611,'Number %d observed %d time(s)' % (s['last'],n),15,(173,211,198))


def categories(s):
    if s['mode'] == 0:
        return list(range(2,13)), [(6-abs(7-i))/36.0 for i in range(2,13)], 'Sum = 7', 1/6.0
    if s['mode'] == 1:
        return ['Heads','Tails'], [s['coin_p'],1-s['coin_p']], 'Heads',s['coin_p']
    return ['Red','Black','Green'], [18/37.0,18/37.0,1/37.0], 'Red',18/37.0


def charts(parts, s):
    keys,theory,focus,expected = categories(s)
    counts = s['model'].statistic('outcomes')['frequencies'] if s['n'] else {}
    values = [counts.get(k,0)/float(s['n']) if s['n'] else 0.0 for k in keys]
    # Both series share exactly the same probability axis.
    peak = max(values+theory)
    ceiling = 1.0
    if s['mode'] == 0:
        for candidate in (.20,.25,.50,.75,1.0):
            if peak <= candidate:
                ceiling=candidate
                break
    left,right,top,bottom = 594,1050,239,407
    height=bottom-top
    for i in range(5):
        f=i/4.0; y=bottom-f*height
        line(parts,left,y,right,y,BORDER,1,1)
        text(parts,568,y,'%.0f%%' % (100*f*ceiling),13,MUTED)
    step=(right-left)/float(len(keys))
    bw=min(77,step*.65)
    for i,k in enumerate(keys):
        x=left+(i+.5)*step
        h=values[i]/ceiling*height
        color = (RED,(115,133,156),GREEN)[i] if s['mode']==2 else CYAN
        if h > 0:
            rect(parts,x-bw/2,bottom-h,bw,h,color,z=3)
        ey=bottom-theory[i]/ceiling*height
        line(parts,x-bw/2-3,ey,x+bw/2+3,ey,AMBER,3,4)
        text(parts,x,bottom+13,k,13 if s['mode']==0 else 16,WHITE)
        text(parts,x,bottom+32,'%.1f%%' % (values[i]*100),12 if s['mode']==0 else 15,MUTED)
        text(parts,x,bottom+49,counts.get(k,0),12,MUTED)
    # Small second plot: cumulative relative frequency of a chosen event.
    x0,x1,y0,y1=594,1050,516,605
    for f in (0,.5,1):
        y=y1-f*(y1-y0)
        line(parts,x0,y,x1,y,BORDER,1,1)
        text(parts,568,y,'%d%%' % int(f*100),12,MUTED)
    ey=y1-expected*(y1-y0)
    line(parts,x0,ey,x1,ey,AMBER,2,2)
    history=list(s['history'])
    if s['n']:
        last=(s['n'],s['focus_hits']/float(s['n']))
        if not history or history[-1][0]!=s['n']:
            history.append(last)
    span=max(1,s['n']-1)
    points=[(x0+(x-1)/float(span)*(x1-x0),y1-y*(y1-y0)) for x,y in history]
    for a,b in zip(points[:-1],points[1:]):
        line(parts,a[0],a[1],b[0],b[1],CYAN,2,3)
    if points:
        circle(parts,points[-1][0],points[-1][1],3,CYAN,z=4)
    text(parts,x0,621,'1',12,MUTED)
    text(parts,x1-15,621,str(s['n']) if s['n']>1 else '',12,MUTED)
    text(parts,(x0+x1)/2,621,'Trials',13,MUTED)
    ui.UI_TEXT('convergence_title',552,476,'CONVERGENCE: %s  /  target %.1f%%' % (focus,100*expected),size=16,color=WHITE)


def draw(canvas,s):
    parts=[]
    rect(parts,24,139,500,500,PANEL,BORDER)
    rect(parts,540,139,536,500,PANEL,BORDER)
    rect(parts,40,209,468,418,FELT,FELT_EDGE)
    rect(parts,51,220,446,396,FELT,FELT_EDGE)
    rect(parts,550,207,14,9,CYAN,z=3)
    line(parts,746,211,771,211,AMBER,3,3)
    if s['mode']==0:
        dice_view(parts,s)
    elif s['mode']==1:
        coin_view(parts,s)
    else:
        roulette_view(parts,s)
    charts(parts,s)
    gfx.set_gfx(canvas,parts)
    ui.UI_TEXT('title',24,14,'CASINO LAB  /  PROBABILITY STUDIO',size=30,color=CYAN)
    ui.UI_TEXT('subtitle',24,49,'Play. Observe. Understand.',size=16,color=MUTED)
    ui.UI_TEXT('selected',515,84,NAMES[s['mode']],size=21,color=AMBER)
    ui.UI_TEXT('trial_count',800,19,'TRIALS  %d' % s['n'],size=24,color=WHITE)
    ui.UI_TEXT('seed_value',800,51,'SEED  %d' % SEEDS[s['seed_index']],size=16,color=MUTED)
    status='AUTO ON' if s['auto'] else ('ANIMATING' if s['pending'] is not None else 'READY')
    ui.UI_TEXT('status',800,84,status,size=17,color=GREEN if s['auto'] else WHITE)
    ui.UI_TEXT('experiment_title',43,153,NAMES[s['mode']],size=23,color=WHITE)
    description=('Two fair six-sided dice','Fair or biased coin','European single-zero wheel')[s['mode']]
    ui.UI_TEXT('experiment_subtitle',43,182,description,size=16,color=MUTED)
    ui.UI_TEXT('chart_title',552,153,'OUTCOME DISTRIBUTION',size=23,color=WHITE)
    ui.UI_TEXT('chart_subtitle',552,181,'Relative frequencies (%) and counts',size=15,color=MUTED)
    ui.UI_TEXT('observed_legend',570,201,'Observed',size=15,color=MUTED)
    ui.UI_TEXT('expected_legend',777,201,'Theoretical',size=15,color=MUTED)
    ui.UI_TEXT('note',24,648,s['note'] or 'SPACE: trial   A: auto   B/N: batch   S: seed   R: reset',size=15,color=MUTED)
    ui.UI_TEXT('footer',24,718,'Mathematics only  /  no stakes, balances or money',size=14,color=MUTED)


def adaptive_draw(canvas, s):
    """Map the logical casino scene into the responsive body viewport."""
    draw(canvas, s)
    layout = CURRENT_LAYOUT[0]
    viewport = ui.Viewport(layout['body'], (0, 0, W, H))
    gfx.set_gfx(canvas, transform_parts(canvas.data.get('gfx', []), viewport))
    ui.UI_RESET()
    scale = viewport.scale
    responsive_text('adaptive_title', 24, 14, 'CASINO LAB', 30, CYAN, viewport)
    responsive_text('adaptive_subtitle', 24, 49, 'Probability Studio', 16, MUTED, viewport)
    responsive_text('adaptive_selected', 515, 84, NAMES[s['mode']], 21, AMBER, viewport)
    responsive_text('adaptive_count', 800, 19, 'TRIALS %d' % s['n'], 24, WHITE, viewport)
    responsive_text('adaptive_seed', 800, 51, 'SEED %d' % SEEDS[s['seed_index']], 16, MUTED, viewport)
    status = 'AUTO ON' if s['auto'] else ('RUNNING' if s['pending'] is not None else 'READY')
    responsive_text('adaptive_status', 800, 84, status, 17, GREEN if s['auto'] else WHITE, viewport)
    responsive_text('adaptive_controls', 24, 648,
                    'Trial  Auto  Batch  Seed  Reset', 15, MUTED, viewport)
    responsive_text('adaptive_footer', 24, 718,
                    'Probability experiments  /  no stakes', 14, MUTED, viewport)


def main():
    fc.GAME('frameCraft | Adaptive Casino Lab',window=(W,H),fps=60,background=BG)
    fc.SCENE('casino_lab')

    @fc.SCENE_BUILD('casino_lab')
    def build(ctx):
        size = getattr(ctx, 'window', (W, H))
        CURRENT_LAYOUT[0] = responsive_layout(int(size[0]), int(size[1]))
        states=[new_state(i) for i in range(3)]
        selected=[0]
        canvas=fc.ENTITY('probability_view',(0,0))
        CURRENT_CANVAS[0] = canvas
        controls=(('dice',['1'],'1 Dice'),('coin',['2'],'2 Coin'),('roulette',['3'],'3 Roulette'),
                  ('roll',['space'],'Trial'),('auto',['a'],'Auto'),('batch100',['b'],'+100'),
                  ('batch1000',['n'],'+1000'),('seed',['s'],'Seed'),('reset',['r'],'Reset'))
        for area, control in zip(CURRENT_LAYOUT[0]['controls'], controls):
            name,keys,label=control
            fc.BIND(name,keys)
            fc.VBUTTON('casino_'+name,name,area,label)
        for name,keys in (('previous',['left']),('next',['right']),('prob_down',['down']),('prob_up',['up'])):
            fc.BIND(name,keys)

        def update(frame):
            dt = min(max(frame.dt, 0), .05)
            previous = selected[0]
            if frame.pressed('dice'):
                selected[0] = 0
            elif frame.pressed('coin'):
                selected[0] = 1
            elif frame.pressed('roulette'):
                selected[0] = 2
            elif frame.pressed('previous'):
                selected[0] = (previous - 1) % 3
            elif frame.pressed('next'):
                selected[0] = (previous + 1) % 3
            mode = selected[0]
            if mode != previous:
                states[previous]['auto'] = False
            s = states[mode]
            seed_index, coin_p = s['seed_index'], s['coin_p']
            if frame.pressed('reset'):
                s = states[mode] = new_state(mode, seed_index, coin_p)
            elif frame.pressed('seed'):
                s = states[mode] = new_state(mode, (seed_index + 1) % len(SEEDS), coin_p)
            elif mode == 1:
                change = 0
                if frame.pressed('prob_up'):
                    change = .05
                elif frame.pressed('prob_down'):
                    change = -.05
                new_p = round(max(0.0, min(1.0, coin_p + change)), 2)
                if new_p != coin_p:
                    s = states[mode] = new_state(mode, seed_index, new_p)
                    s['note'] = 'Probability changed; statistics reset.'
            if frame.pressed('batch100'):
                batch(s, 100)
            elif frame.pressed('batch1000'):
                batch(s, 1000)
            elif frame.pressed('roll'):
                begin(s)
            if frame.pressed('auto'):
                s['auto'] = not s['auto']
            advance(s, dt)
            adaptive_draw(canvas, s)

        fc.RULE(update)

    fc.START_STANDALONE('casino_lab')


if __name__ == '__main__':
    main()

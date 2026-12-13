# frameCraftPhysics - Physics Engine
# Build. Simulate. Explore.
"""Small translational 2D physics engine. No pygame dependency.
Coordinates: x right, y up; SI units recommended. No angular dynamics.
"""
import math


def number(value, name='value'):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(name + ' must be numeric')
    v = float(value)
    if not (-1e100 < v < 1e100):
        raise ValueError(name + ' must be finite and bounded')
    return v


def vec(value):
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        raise ValueError('Expected a two-component vector')
    return (number(value[0]), number(value[1]))


def positive(value, name):
    v = number(value, name)
    if v <= 0:
        raise ValueError(name + ' must be positive')
    return v


def nonnegative(value, name):
    v = number(value, name)
    if v < 0:
        raise ValueError(name + ' must be nonnegative')
    return v


def length(x, y):
    return math.sqrt(x*x + y*y)


class Body(object):
    def __init__(self, position=(0, 0), velocity=(0, 0), mass=1,
                 radius=0.5, size=None, static=False, restitution=0.8,
                 friction=0.0, drag=0.0, gravity_scale=1.0, collision=True):
        self.x, self.y = vec(position)
        self.vx, self.vy = vec(velocity)
        self.mass = positive(mass, 'mass')
        self.static = bool(static)
        self.inv_mass = 0.0 if self.static else 1.0/self.mass
        if self.static:
            self.vx = self.vy = 0.0
        self.shape = 'circle' if size is None else 'box'
        self.radius = positive(radius, 'radius')
        self.width, self.height = (2*self.radius, 2*self.radius) if size is None else vec(size)
        positive(self.width, 'width')
        positive(self.height, 'height')
        self.restitution = nonnegative(restitution, 'restitution')
        if self.restitution > 1:
            raise ValueError('restitution must be <= 1')
        self.friction = nonnegative(friction, 'friction')
        self.drag = nonnegative(drag, 'drag')
        self.gravity_scale = number(gravity_scale)
        self.collision = bool(collision)
        self.fx = self.fy = self.ax = self.ay = 0.0
        self.name = None

    def set_position(self, value):
        self.x, self.y = vec(value)

    def set_velocity(self, value):
        vx, vy = vec(value)
        if not self.static:
            self.vx, self.vy = vx, vy

    def apply_force(self, force):
        """Force for the next fixed step only; use a force model for persistence."""
        x, y = vec(force)
        self.fx += x
        self.fy += y

    def apply_impulse(self, impulse):
        x, y = vec(impulse)
        self.vx += x*self.inv_mass
        self.vy += y*self.inv_mass

    def speed(self):
        return length(self.vx, self.vy)

    def momentum(self):
        return (self.mass*self.vx, self.mass*self.vy)

    def kinetic_energy(self):
        return 0.5*self.mass*(self.vx*self.vx + self.vy*self.vy)


class Circle(Body):
    def __init__(self, radius=0.5, **kwargs):
        Body.__init__(self, radius=radius, **kwargs)


class Box(Body):
    def __init__(self, size=(1, 1), **kwargs):
        Body.__init__(self, size=size, **kwargs)


class Spring(object):
    def __init__(self, a, b, stiffness, rest_length, damping=0):
        self.a, self.b = a, b
        self.stiffness = nonnegative(stiffness, 'stiffness')
        self.rest_length = nonnegative(rest_length, 'rest_length')
        self.damping = nonnegative(damping, 'damping')

    def __call__(self, world):
        a, b = self.a, self.b
        dx, dy = b.x-a.x, b.y-a.y
        d = length(dx, dy)
        if d < 1e-12:
            return
        nx, ny = dx/d, dy/d
        relative = (b.vx-a.vx)*nx + (b.vy-a.vy)*ny
        f = self.stiffness*(d-self.rest_length) + self.damping*relative
        a.apply_force((f*nx, f*ny))
        b.apply_force((-f*nx, -f*ny))


class PairGravity(object):
    """Softened Newtonian attraction; choose G for the model's units."""
    def __init__(self, G=6.67430e-11, softening=0.01):
        self.G = nonnegative(G, 'G')
        self.softening = positive(softening, 'softening')

    def __call__(self, world):
        bodies = world.bodies
        for i in range(len(bodies)):
            a = bodies[i]
            for j in range(i+1, len(bodies)):
                b = bodies[j]
                dx, dy = b.x-a.x, b.y-a.y
                r2 = dx*dx + dy*dy + self.softening*self.softening
                f = self.G*a.mass*b.mass/(r2*math.sqrt(r2))
                a.apply_force((f*dx, f*dy))
                b.apply_force((-f*dx, -f*dy))


def contact(a, b):
    """Return normal from a toward b and penetration, or None."""
    dx, dy = b.x-a.x, b.y-a.y
    if a.shape == 'circle' and b.shape == 'circle':
        d = length(dx, dy)
        p = a.radius+b.radius-d
        if p <= 0:
            return None
        if d < 1e-12:
            return (1.0, 0.0, p)
        return (dx/d, dy/d, p)
    if a.shape == 'box' and b.shape == 'box':
        px = (a.width+b.width)*0.5-abs(dx)
        py = (a.height+b.height)*0.5-abs(dy)
        if px <= 0 or py <= 0:
            return None
        if px < py:
            return (1.0 if dx >= 0 else -1.0, 0.0, px)
        return (0.0, 1.0 if dy >= 0 else -1.0, py)
    if a.shape == 'box':
        c = contact(b, a)
        return None if c is None else (-c[0], -c[1], c[2])
    # Circle a against axis-aligned box b.
    hx, hy = b.width*0.5, b.height*0.5
    qx = max(-hx, min(hx, a.x-b.x))
    qy = max(-hy, min(hy, a.y-b.y))
    nx, ny = b.x+qx-a.x, b.y+qy-a.y
    d = length(nx, ny)
    if d > 1e-12:
        p = a.radius-d
        return None if p <= 0 else (nx/d, ny/d, p)
    # Centre inside box: choose nearest escape face.
    px, py = hx-abs(dx), hy-abs(dy)
    if px < py:
        return (1.0 if dx >= 0 else -1.0, 0.0, a.radius+px)
    return (0.0, 1.0 if dy >= 0 else -1.0, a.radius+py)


def resolve(a, b, c):
    nx, ny, p = c
    inv = a.inv_mass+b.inv_mass
    if inv == 0:
        return
    correction = max(0.0, p-0.00001)*0.9/inv
    a.x -= correction*a.inv_mass*nx
    a.y -= correction*a.inv_mass*ny
    b.x += correction*b.inv_mass*nx
    b.y += correction*b.inv_mass*ny
    vx, vy = b.vx-a.vx, b.vy-a.vy
    vn = vx*nx+vy*ny
    if vn >= 0:
        return
    e = min(a.restitution, b.restitution) if vn < -0.1 else 0.0
    j = -(1+e)*vn/inv
    a.apply_impulse((-j*nx, -j*ny))
    b.apply_impulse((j*nx, j*ny))
    tx, ty = -ny, nx
    vt = (b.vx-a.vx)*tx+(b.vy-a.vy)*ty
    limit = j*math.sqrt(a.friction*b.friction)
    jt = max(-limit, min(limit, -vt/inv))
    a.apply_impulse((-jt*tx, -jt*ty))
    b.apply_impulse((jt*tx, jt*ty))


class World(object):
    def __init__(self, gravity=(0, -9.81), fixed_dt=1.0/120, max_steps=8,
                 bounds=None, max_bodies=128):
        self.gravity = vec(gravity)
        self.fixed_dt = positive(fixed_dt, 'fixed_dt')
        self.max_steps = int(max_steps)
        self.max_bodies = int(max_bodies)
        if not 1 <= self.max_steps <= 32 or not 1 <= self.max_bodies <= 256:
            raise ValueError('Invalid resource limits')
        self.bodies = []
        self.by_name = {}
        self.forces = []
        self.time = self.accumulator = self.dropped_time = 0.0
        self.contacts = []
        self.bounds = None
        if bounds is not None:
            if len(bounds) != 4:
                raise ValueError('bounds = xmin, ymin, xmax, ymax')
            x0,y0,x1,y1 = [number(v) for v in bounds]
            if x1 <= x0 or y1 <= y0:
                raise ValueError('Invalid bounds')
            self.bounds = (x0,y0,x1,y1)

    def add(self, name, body):
        if name in self.by_name or body in self.bodies:
            raise ValueError('Duplicate body: '+str(name))
        if len(self.bodies) >= self.max_bodies:
            raise ValueError('Body limit reached')
        if self.bounds and not body.static:
            x0,y0,x1,y1 = self.bounds
            if body.width > x1-x0 or body.height > y1-y0:
                raise ValueError('Body larger than bounds')
        body.name = name
        self.bodies.append(body)
        self.by_name[name] = body
        return body

    def add_force(self, model):
        self.forces.append(model)
        return model

    def _walls(self, b):
        if self.bounds is None or b.static or not b.collision:
            return
        x0,y0,x1,y1 = self.bounds
        lo,hi = x0+b.width/2, x1-b.width/2
        if b.x < lo:
            b.x = lo
            if b.vx < 0: b.vx = -b.vx*b.restitution
        elif b.x > hi:
            b.x = hi
            if b.vx > 0: b.vx = -b.vx*b.restitution
        lo,hi = y0+b.height/2, y1-b.height/2
        if b.y < lo:
            b.y = lo
            if b.vy < 0: b.vy = -b.vy*b.restitution if b.vy < -0.1 else 0.0
        elif b.y > hi:
            b.y = hi
            if b.vy > 0: b.vy = -b.vy*b.restitution

    def tick(self):
        """Advance exactly one fixed step (semi-implicit Euler)."""
        h = self.fixed_dt
        for model in self.forces:
            model(self)
        for b in self.bodies:
            if not b.static:
                b.ax = self.gravity[0]*b.gravity_scale+(b.fx-b.drag*b.vx)*b.inv_mass
                b.ay = self.gravity[1]*b.gravity_scale+(b.fy-b.drag*b.vy)*b.inv_mass
                b.vx += b.ax*h
                b.vy += b.ay*h
                b.x += b.vx*h
                b.y += b.vy*h
            b.fx = b.fy = 0.0
            self._walls(b)
        self.contacts = []
        for i in range(len(self.bodies)):
            a = self.bodies[i]
            for j in range(i+1, len(self.bodies)):
                b = self.bodies[j]
                if not a.collision or not b.collision or (a.static and b.static):
                    continue
                c = contact(a,b)
                if c is not None:
                    resolve(a,b,c)
                    self.contacts.append((a.name,b.name))
        for b in self.bodies:
            self._walls(b)
        self.time += h

    def step(self, dt, on_tick=None):
        """Advance bounded fixed steps; return number executed. Excess time is counted."""
        dt = nonnegative(dt, 'dt')
        cap = self.fixed_dt*self.max_steps
        pending = self.accumulator+dt
        if pending > cap:
            self.dropped_time += pending-cap
            pending = cap
        self.accumulator = pending
        count = 0
        while self.accumulator+1e-12 >= self.fixed_dt and count < self.max_steps:
            self.accumulator = max(0.0, self.accumulator-self.fixed_dt)
            self.tick()
            count += 1
            if on_tick is not None:
                on_tick(self)
        return count

    def kinetic_energy(self):
        return sum([b.kinetic_energy() for b in self.bodies])


class EntityBinding(object):
    """One-way body-to-frameCraft pixel entity bridge; no private Core API."""
    def __init__(self, body, entity, scale=1, origin=(0,0)):
        self.body, self.entity = body, entity
        self.scale = positive(scale, 'scale')
        self.origin = vec(origin)
        if entity.space != 'px':
            raise ValueError('Physics requires pixel-space entity')
        self.sync()

    def sync(self):
        b,e = self.body,self.entity
        e.x = self.origin[0]+b.x*self.scale
        e.y = self.origin[1]-b.y*self.scale
        e.vx = e.vy = 0.0

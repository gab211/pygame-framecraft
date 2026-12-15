# frameCraftPhysics - Physics Engine
# Build. Simulate. Explore.
"""Small 2D physics engine. No pygame dependency.
Coordinates: x right, y up; SI units recommended. Angles are degrees and
angular velocity degrees/second; torque is force*distance (N m in SI).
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
                 friction=0.0, drag=0.0, gravity_scale=1.0, collision=True,
                 angle=0, sensor=False, angular_velocity=0,
                 fixed_rotation=True, angular_damping=0, inertia=None):
        self.x, self.y = vec(position)
        self.vx, self.vy = vec(velocity)
        self.mass = positive(mass, 'mass')
        self.static = bool(static)
        self.inv_mass = 0.0 if self.static else 1.0/self.mass
        if self.static:
            self.vx = self.vy = 0.0
        self.shape = 'circle' if size is None else 'box'
        self.angle = number(angle, 'angle')
        if self.shape == 'circle' and self.angle != 0:
            raise ValueError('Circle angle is not supported')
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
        self.sensor = bool(sensor)
        self.fixed_rotation = bool(fixed_rotation)
        self.angular_velocity = number(angular_velocity, 'angular_velocity')
        self.angular_damping = nonnegative(angular_damping, 'angular_damping')
        self._inertia_override = None if inertia is None else positive(inertia, 'inertia')
        self.inertia = self._calculate_inertia()
        self.inv_inertia = (0.0 if self.static or self.fixed_rotation else 1.0/self.inertia)
        if self.inv_inertia == 0:
            self.angular_velocity = 0.0
        self.torque = self.angular_acceleration = 0.0
        self.fx = self.fy = self.ax = self.ay = 0.0
        self.name = None

    def _calculate_inertia(self):
        if self._inertia_override is not None:
            return self._inertia_override
        if self.shape == 'circle':
            return 0.5*self.mass*self.radius*self.radius
        if self.shape != 'polygon':
            return self.mass*(self.width*self.width+self.height*self.height)/12.0
        verts = self.vertices
        cross_sum = cx_sum = cy_sum = moment_sum = 0.0
        for i in range(len(verts)):
            x0,y0=verts[i]; x1,y1=verts[(i+1)%len(verts)]
            cross=x0*y1-x1*y0
            cross_sum += cross
            cx_sum += (x0+x1)*cross
            cy_sum += (y0+y1)*cross
            moment_sum += cross*(x0*x0+x0*x1+x1*x1+y0*y0+y0*y1+y1*y1)
        area2 = cross_sum
        cx,cy=cx_sum/(3.0*area2),cy_sum/(3.0*area2)
        area=abs(area2)*0.5
        polar=abs(moment_sum)/12.0
        # Inertia about the body's actual origin includes the parallel-axis term.
        return self.mass*polar/area

    def set_position(self, value):
        self.x, self.y = vec(value)

    def set_velocity(self, value):
        vx, vy = vec(value)
        if not self.static:
            self.vx, self.vy = vx, vy

    def set_angle(self, value):
        self.angle = number(value, 'angle')

    def set_angular_velocity(self, value):
        value = number(value, 'angular_velocity')
        if self.inv_inertia:
            self.angular_velocity = value

    def apply_force(self, force, point=None):
        """Force for the next fixed step only; use a force model for persistence."""
        x, y = vec(force)
        self.fx += x
        self.fy += y
        if point is not None and self.inv_inertia:
            px,py=vec(point)
            self.torque += (px-self.x)*y-(py-self.y)*x

    def apply_impulse(self, impulse, point=None):
        x, y = vec(impulse)
        self.vx += x*self.inv_mass
        self.vy += y*self.inv_mass
        if point is not None and self.inv_inertia:
            px,py=vec(point)
            self.angular_velocity += ((px-self.x)*y-(py-self.y)*x)*self.inv_inertia*180.0/math.pi

    def apply_torque(self, torque):
        if self.inv_inertia:
            self.torque += number(torque, 'torque')

    def restore_rotation(self):
        self.angle = getattr(self, '_initial_angle', self.angle)
        self.angular_velocity = getattr(self, '_initial_angular_velocity', self.angular_velocity)

    def speed(self):
        return length(self.vx, self.vy)

    def momentum(self):
        return (self.mass*self.vx, self.mass*self.vy)

    def kinetic_energy(self):
        return 0.5*self.mass*(self.vx*self.vx + self.vy*self.vy)+0.5*self.inertia*(self.angular_velocity*math.pi/180.0)**2


class Circle(Body):
    def __init__(self, radius=0.5, **kwargs):
        Body.__init__(self, radius=radius, **kwargs)


class Box(Body):
    def __init__(self, size=(1, 1), angle=0, **kwargs):
        kwargs['angle'] = angle
        Body.__init__(self, size=size, **kwargs)


def _validated_vertices(vertices):
    if not isinstance(vertices, (list, tuple)) or len(vertices) < 3:
        raise ValueError('Polygon requires at least three vertices')
    points = [vec(point) for point in vertices]
    sign = 0
    for i in range(len(points)):
        a, b, c = points[i-1], points[i], points[(i+1) % len(points)]
        cross = (b[0]-a[0])*(c[1]-b[1])-(b[1]-a[1])*(c[0]-b[0])
        if abs(cross) < 1e-12:
            continue
        current = 1 if cross > 0 else -1
        if sign and current != sign:
            raise ValueError('Polygon must be convex and non-degenerate')
        sign = current
    area = sum([points[i][0]*points[(i+1)%len(points)][1]-points[(i+1)%len(points)][0]*points[i][1] for i in range(len(points))])
    if not sign or abs(area) < 1e-12:
        raise ValueError('Polygon must be convex and non-degenerate')
    return tuple(points)


class Polygon(Body):
    def __init__(self, vertices, angle=0, **kwargs):
        self.vertices = _validated_vertices(vertices)
        xs = [p[0] for p in self.vertices]
        ys = [p[1] for p in self.vertices]
        Body.__init__(self, size=(max(xs)-min(xs), max(ys)-min(ys)), angle=angle, **kwargs)
        self.shape = 'polygon'
        if self._inertia_override is None:
            self.inertia = self._calculate_inertia()
            self.inv_inertia = 0.0 if self.static or self.fixed_rotation else 1.0/self.inertia


def world_vertices(body):
    """Return the body's convex vertices in world coordinates."""
    local = body.vertices if body.shape == 'polygon' else ((-body.width/2,-body.height/2),(body.width/2,-body.height/2),(body.width/2,body.height/2),(-body.width/2,body.height/2))
    angle = body.angle*math.pi/180.0
    c, s = math.cos(angle), math.sin(angle)
    return [(body.x+x*c-y*s, body.y+x*s+y*c) for x,y in local]


def _ray_body(body, ox, oy, dx, dy, limit):
    if body.shape == 'circle':
        x, y = ox-body.x, oy-body.y
        c = x*x+y*y-body.radius*body.radius
        if c <= 0:
            return (0.0, (0.0, 0.0))
        b = x*dx+y*dy
        disc = b*b-c
        if disc < 0: return None
        t = -b-math.sqrt(disc)
        if t < 0 or t > limit: return None
        px, py = ox+t*dx-body.x, oy+t*dy-body.y
        d = length(px,py)
        return (t,(px/d,py/d))
    points = world_vertices(body)
    inside = True
    lo, hi = 0.0, limit
    enter_normal = (0.0,0.0)
    for i in range(len(points)):
        p,q=points[i],points[(i+1)%len(points)]
        ex,ey=q[0]-p[0],q[1]-p[1]
        # Convex vertices are consistently wound; derive outward normal.
        area=sum([points[j][0]*points[(j+1)%len(points)][1]-points[(j+1)%len(points)][0]*points[j][1] for j in range(len(points))])
        sign=1.0 if area>0 else -1.0
        nx,ny=sign*ey/length(ex,ey),-sign*ex/length(ex,ey)
        numerator=(p[0]-ox)*nx+(p[1]-oy)*ny
        denominator=dx*nx+dy*ny
        if numerator < 0: inside=False
        if abs(denominator)<1e-12:
            if numerator < 0: return None
            continue
        t=numerator/denominator
        if denominator < 0:
            if t>lo: lo,enter_normal=t,(nx,ny)
        else: hi=min(hi,t)
        if lo>hi: return None
    if inside: return (0.0,(0.0,0.0))
    if lo<0 or lo>limit: return None
    return (lo,enter_normal)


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
    if a.shape == 'circle' and b.shape in ('box', 'polygon') and (b.shape == 'polygon' or b.angle != 0):
        return _circle_convex(a,b)
    if b.shape == 'circle' and a.shape in ('box', 'polygon') and (a.shape == 'polygon' or a.angle != 0):
        c = _circle_convex(b,a)
        return None if c is None else (-c[0],-c[1],c[2])
    if a.shape in ('box','polygon') and b.shape in ('box','polygon') and (a.shape == 'polygon' or b.shape == 'polygon' or a.angle != 0 or b.angle != 0):
        return _convex_contact(a,b)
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


def _circle_convex(circle, body):
    points = world_vertices(body)
    inside = True
    closest, best = None, None
    for i in range(len(points)):
        p, q = points[i], points[(i+1)%len(points)]
        ex,ey = q[0]-p[0],q[1]-p[1]
        cross = ex*(circle.y-p[1])-ey*(circle.x-p[0])
        if cross < -1e-10: inside = False
        t = max(0.0,min(1.0,((circle.x-p[0])*ex+(circle.y-p[1])*ey)/(ex*ex+ey*ey)))
        candidate = (p[0]+t*ex,p[1]+t*ey)
        d2 = (circle.x-candidate[0])**2+(circle.y-candidate[1])**2
        if best is None or d2 < best:
            best,closest = d2,candidate
    d = math.sqrt(best)
    if not inside and d >= circle.radius: return None
    if inside:
        nx,ny = circle.x-closest[0],circle.y-closest[1]
        if d < 1e-12: nx,ny,d=body.x-circle.x,body.y-circle.y,length(body.x-circle.x,body.y-circle.y)
        if d < 1e-12: nx,ny,d=1,0,1
        return (nx/d,ny/d,circle.radius+d)
    if d < 1e-12: return None
    return ((closest[0]-circle.x)/d,(closest[1]-circle.y)/d,circle.radius-d)


def _convex_contact(a,b):
    av,bv=world_vertices(a),world_vertices(b)
    overlap_best=None; normal=None
    for points in (av,bv):
        for i in range(len(points)):
            p,q=points[i],points[(i+1)%len(points)]
            ex,ey=q[0]-p[0],q[1]-p[1]; d=length(ex,ey)
            nx,ny=-ey/d,ex/d
            pa=[v[0]*nx+v[1]*ny for v in av]; pb=[v[0]*nx+v[1]*ny for v in bv]
            overlap=min(max(pa),max(pb))-max(min(pa),min(pb))
            if overlap <= 0: return None
            if overlap_best is None or overlap < overlap_best:
                overlap_best,normal=overlap,(nx,ny)
    if (b.x-a.x)*normal[0]+(b.y-a.y)*normal[1]<0: normal=(-normal[0],-normal[1])
    return (normal[0],normal[1],overlap_best)


def resolve(a, b, c):
    """Resolve contact; return applied normal impulse magnitude."""
    nx, ny, p = c
    point = _contact_point(a,b,c)
    rax,ray=point[0]-a.x,point[1]-a.y
    rbx,rby=point[0]-b.x,point[1]-b.y
    cross_a=rax*ny-ray*nx
    cross_b=rbx*ny-rby*nx
    inv = (
        a.inv_mass + b.inv_mass
        + cross_a * cross_a * a.inv_inertia
        + cross_b * cross_b * b.inv_inertia
    )
    if inv == 0:
        return 0.0
    correction = max(0.0, p-0.00001)*0.9/(a.inv_mass+b.inv_mass or inv)
    a.x -= correction*a.inv_mass*nx
    a.y -= correction*a.inv_mass*ny
    b.x += correction*b.inv_mass*nx
    b.y += correction*b.inv_mass*ny
    rax, ray = point[0] - a.x, point[1] - a.y
    rbx, rby = point[0] - b.x, point[1] - b.y
    wa=a.angular_velocity*math.pi/180.0
    wb=b.angular_velocity*math.pi/180.0
    vx, vy = b.vx-wb*rby-a.vx+wa*ray, b.vy+wb*rbx-a.vy-wa*rax
    vn = vx*nx+vy*ny
    if vn >= 0:
        return 0.0
    e = min(a.restitution, b.restitution) if vn < -0.1 else 0.0
    j = -(1+e)*vn/inv
    a.apply_impulse((-j*nx, -j*ny),point)
    b.apply_impulse((j*nx, j*ny),point)
    wa = a.angular_velocity * math.pi / 180.0
    wb = b.angular_velocity * math.pi / 180.0
    tx, ty = -ny, nx
    vt = (b.vx-wb*rby-a.vx+wa*ray)*tx+(b.vy+wb*rbx-a.vy-wa*rax)*ty
    tangent_inv = (
        a.inv_mass + b.inv_mass
        + (rax * ty - ray * tx)**2 * a.inv_inertia
        + (rbx * ty - rby * tx)**2 * b.inv_inertia
    )
    limit = j*math.sqrt(a.friction*b.friction)
    jt = max(-limit, min(limit, -vt/tangent_inv)) if tangent_inv else 0.0
    a.apply_impulse((-jt*tx, -jt*ty),point)
    b.apply_impulse((jt*tx, jt*ty),point)
    return j


def _contact_point(a, b, c):
    nx, ny, _ = c
    tx, ty = -ny, nx

    def feature(body, sign):
        if body.shape == 'circle':
            points = [
                (body.x + sign * nx * body.radius,
                 body.y + sign * ny * body.radius)
            ]
        else:
            points = world_vertices(body)

        n = max(
            sign * (x * nx + y * ny)
            for x, y in points
        )

        ts = [
            x * tx + y * ty
            for x, y in points
            if abs(sign * (x * nx + y * ny) - n) < 1e-8
        ]

        return sign * n, min(ts), max(ts)

    an, alo, ahi = feature(a, 1)
    bn, blo, bhi = feature(b, -1)

    t = (max(alo, blo) + min(ahi, bhi)) * 0.5
    n = (an + bn) * 0.5

    return (
        n * nx + t * tx,
        n * ny + t * ty
    )


class ContactInfo(object):
    """Contact snapshot. Normal points from body_a toward body_b."""
    def __init__(self, a, b, point, normal, penetration, approach_speed, normal_impulse):
        self.body_a, self.body_b = a, b
        self.point, self.normal = point, normal
        self.penetration = penetration
        self.approach_speed = approach_speed
        self.normal_impulse = normal_impulse


class SensorInfo(object):
    """Sensor overlap snapshot; distinct from physical ContactInfo."""
    def __init__(self, a, b):
        self.body_a, self.body_b = a, b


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
        self.contact_info = []
        self.events = []
        self._active_contacts = {}
        self.sensor_events = []
        self._active_sensors = {}
        self._event_limit = 512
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
            if body.shape == 'circle':
                bw,bh=body.width,body.height
            else:
                pts=world_vertices(body)
                bw=max([p[0] for p in pts])-min([p[0] for p in pts])
                bh=max([p[1] for p in pts])-min([p[1] for p in pts])
            if bw > x1-x0 or bh > y1-y0:
                raise ValueError('Body larger than bounds')
        body.name = name
        self.bodies.append(body)
        self.by_name[name] = body
        return body

    def add_force(self, model):
        self.forces.append(model)
        return model

    def raycast(self, origin, direction, max_distance, exclude=None, include_sensors=False):
        """Return nearest hit dict or None. Origin-inside hits have distance 0 and zero normal."""
        ox, oy = vec(origin)
        dx, dy = vec(direction)
        magnitude = length(dx, dy)
        if magnitude <= 1e-12:
            raise ValueError('direction must be nonzero')
        dx, dy = dx/magnitude, dy/magnitude
        limit = nonnegative(max_distance, 'max_distance')
        nearest = None
        for body in self.bodies:
            if body is exclude or not body.collision or (body.sensor and not include_sensors):
                continue
            hit = _ray_body(body, ox, oy, dx, dy, limit)
            if hit is not None and (nearest is None or hit[0] < nearest['distance']):
                nearest = {'body': body, 'point': (ox+dx*hit[0], oy+dy*hit[0]),
                           'distance': hit[0], 'normal': hit[1]}
        return nearest

    def reset_events(self):
        """Clear tracked contact lifecycle and unread events."""
        self._active_contacts = {}
        self._active_sensors = {}
        self.events = []
        self.sensor_events = []
        self.contact_info = []

    def _walls(self, b):
        if self.bounds is None or b.static or not b.collision:
            return
        x0,y0,x1,y1 = self.bounds
        if b.shape == 'circle':
            pts=None; halfw,halfh=b.width/2,b.height/2
        else:
            pts=world_vertices(b)
            halfw=(max([p[0] for p in pts])-min([p[0] for p in pts]))/2
            halfh=(max([p[1] for p in pts])-min([p[1] for p in pts]))/2
        lo,hi = x0+halfw, x1-halfw
        if b.x < lo:
            b.x = lo
            if b.vx < 0: b.vx = -b.vx*b.restitution
        elif b.x > hi:
            b.x = hi
            if b.vx > 0: b.vx = -b.vx*b.restitution
        lo,hi = y0+halfh, y1-halfh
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
                if b.inv_inertia:
                    b.angular_acceleration = b.torque/b.inertia*180.0/math.pi
                    b.angular_velocity = (b.angular_velocity+b.angular_acceleration*h)/(1.0+b.angular_damping*h)
                    b.angle += b.angular_velocity*h
            b.fx = b.fy = b.torque = 0.0
            self._walls(b)
        self.contacts = []
        self.contact_info = []
        sensor_current = {}
        current = {}
        for i in range(len(self.bodies)):
            a = self.bodies[i]
            for j in range(i+1, len(self.bodies)):
                b = self.bodies[j]
                if not a.collision or not b.collision or (a.static and b.static):
                    continue
                c = contact(a,b)
                if c is not None:
                    if a.sensor or b.sensor:
                        if a.sensor:
                            key = (id(a), id(b))
                        else:
                            key = (id(b), id(a))
                        info = SensorInfo(a,b)
                        sensor_current[key] = info
                        self.sensor_events.append({'type': 'stay' if key in self._active_sensors else 'begin', 'sensor': info})
                        continue
                    nx, ny, penetration = c
                    point = _contact_point(a,b,c)
                    ra=(point[0]-a.x,point[1]-a.y); rb=(point[0]-b.x,point[1]-b.y)
                    av=(a.vx-a.angular_velocity*math.pi/180.0*ra[1],a.vy+a.angular_velocity*math.pi/180.0*ra[0])
                    bv=(b.vx-b.angular_velocity*math.pi/180.0*rb[1],b.vy+b.angular_velocity*math.pi/180.0*rb[0])
                    approach = max(0.0, -((bv[0]-av[0])*nx+(bv[1]-av[1])*ny))
                    impulse = resolve(a,b,c)
                    self.contacts.append((a.name,b.name))
                    info = ContactInfo(a,b,point,(nx,ny),penetration,approach,impulse)
                    self.contact_info.append(info)
                    key = (id(a), id(b))
                    current[key] = info
                    kind = 'stay' if key in self._active_contacts else 'begin'
                    self.events.append({'type':kind, 'contact':info})
        for key in self._active_contacts:
            if key not in current:
                self.events.append({'type':'end', 'contact':self._active_contacts[key]})
        if len(self.events) > self._event_limit:
            self.events = self.events[-self._event_limit:]
        self._active_contacts = current
        for key in self._active_sensors:
            if key not in sensor_current:
                self.sensor_events.append({'type':'end', 'sensor':self._active_sensors[key]})
        self._active_sensors = sensor_current
        if len(self.sensor_events) > self._event_limit:
            self.sensor_events = self.sensor_events[-self._event_limit:]
        for b in self.bodies:
            self._walls(b)
        self.time += h

    def step(self, dt, on_tick=None):
        """Advance bounded fixed steps; return number executed. Excess time is counted."""
        dt = nonnegative(dt, 'dt')
        self.events = []
        self.sensor_events = []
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
        e.angle = -b.angle
        e.vx = e.vy = 0.0

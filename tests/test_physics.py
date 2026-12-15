import pytest

import frameCraftPhysics as ph


def test_constant_gravity_advances_velocity_and_position():
    world = ph.World(gravity=(0, -10), fixed_dt=0.1)
    body = world.add("ball", ph.Circle(radius=0.1))
    world.tick()
    assert body.vy == pytest.approx(-1)
    assert body.y == pytest.approx(-0.1)


def test_static_body_does_not_move_under_gravity_or_impulse():
    world = ph.World(gravity=(0, -10), fixed_dt=0.1)
    body = world.add("wall", ph.Box(size=(2, 1), static=True))
    body.apply_impulse((10, 10))
    world.tick()
    assert (body.x, body.y, body.vx, body.vy) == (0, 0, 0, 0)


@pytest.mark.parametrize("a,b", [
    (ph.Circle(radius=1, position=(0, 0)), ph.Circle(radius=1, position=(1, 0))),
    (ph.Circle(radius=0.5, position=(0.8, 0)), ph.Box(size=(1, 1))),
    (ph.Box(size=(2, 2), position=(0, 0)), ph.Box(size=(2, 2), position=(1, 0))),
])
def test_circle_and_box_collision_contacts_are_recorded(a, b):
    world = ph.World(gravity=(0, 0), fixed_dt=0.1)
    world.add("a", a)
    world.add("b", b)
    world.tick()
    assert world.contacts == [("a", "b")]


def test_equal_mass_elastic_collision_transfers_velocity():
    world = ph.World(gravity=(0, 0), fixed_dt=0.01)
    a = world.add("a", ph.Circle(radius=1, position=(-0.9, 0), velocity=(1, 0), restitution=1))
    b = world.add("b", ph.Circle(radius=1, position=(0.9, 0), restitution=1))
    world.tick()
    assert a.vx == pytest.approx(0, abs=1e-8)
    assert b.vx == pytest.approx(1, abs=1e-8)


def test_fixed_step_accumulates_and_limits_work():
    world = ph.World(gravity=(0, 0), fixed_dt=0.1, max_steps=2)
    assert world.step(0.05) == 0
    assert world.step(1) == 2
    assert world.time == pytest.approx(0.2)
    assert world.dropped_time == pytest.approx(0.85)


@pytest.mark.parametrize("a,b", [
    (ph.Circle(radius=0.5, position=(0, 0.45)), ph.Box(size=(4, 0.3), angle=-15, static=True)),
    (ph.Box(size=(2, 1), angle=20), ph.Polygon([(-1, -1), (1, -1), (0, 1)], position=(0.5, 0))),
    (ph.Polygon([(-1, 0), (1, 0), (0, 1)]), ph.Polygon([(-1, 0), (1, 0), (0, 1)], position=(0, 0.5))),
])
def test_rotated_and_polygon_contacts(a,b):
    world=ph.World(gravity=(0,0))
    world.add('a',a); world.add('b',b); world.tick()
    assert world.contacts == [('a','b')]


def test_contact_info_and_normal_impulse():
    world = ph.World(gravity=(0, 0), fixed_dt=0.1)
    a = world.add('a', ph.Circle(radius=1, position=(-0.9, 0), velocity=(1, 0), restitution=1))
    b = world.add('b', ph.Circle(radius=1, position=(0.9, 0), restitution=1))
    world.tick()
    info = world.contact_info[0]
    assert (info.body_a, info.body_b) == (a, b)
    assert info.normal == pytest.approx((1, 0))
    assert info.point[0] == pytest.approx(0.05)
    assert info.penetration > 0
    assert info.approach_speed == pytest.approx(1)
    assert info.normal_impulse == pytest.approx(1)


def test_collision_event_lifecycle_across_fixed_steps_and_reset():
    world = ph.World(gravity=(0, 0), fixed_dt=0.1, max_steps=3)
    a = world.add('a', ph.Circle(radius=1, position=(-0.9, 0), velocity=(1, 0), restitution=0))
    b = world.add('b', ph.Circle(radius=1, position=(0.9, 0), restitution=0))
    assert world.step(0.2) == 2
    assert [event['type'] for event in world.events] == ['begin', 'stay']
    world.events = []
    a.set_position((-3, 0))
    a.set_velocity((0, 0))
    assert world.step(0.1) == 1
    assert [event['type'] for event in world.events] == ['end']
    world.reset_events()
    assert world.events == []
    assert world.contact_info == []
    assert world.step(0.1) == 1
    assert world.events == []


def test_sensor_lifecycle_simspec_and_reset():
    import frameCraftSim as sim
    spec = {"schemaVersion":"0.1", "world":{"gravity":[0,0],"fixed_dt":0.1},
            "objects":[{"id":"gate","type":"box","position":[0,0],"size":[2,2],"static":True,"sensor":True},
                       {"id":"ball","type":"circle","position":[0,0],"velocity":[1,0],"radius":0.25}], "paused":False}
    model = sim.Simulation(spec)
    gate, ball = model.world.by_name['gate'], model.world.by_name['ball']
    vx = ball.vx
    model.world.step(0.1)
    assert model.sensor_events()[0]['type'] == 'begin'
    model.world.step(0.1)
    assert model.sensor_events()[0]['type'] == 'stay'
    ball.set_position((4,0))
    model.world.step(0.1)
    assert model.sensor_events()[0]['type'] == 'end'
    assert model.world.contacts == [] and ball.vx == vx
    model.reset()
    assert model.world.sensor_events == [] and model.world._active_sensors == {}


@pytest.mark.parametrize("body", [ph.Circle(radius=1, position=(3,0)),
                                   ph.Box(size=(2,2), position=(4,0), angle=20),
                                   ph.Polygon([(-1,-1),(1,-1),(0,1)], position=(5,0))])
def test_raycast_nearest_exclusion_and_miss(body):
    world = ph.World(gravity=(0,0))
    own = world.add('own', ph.Circle(radius=0.5, position=(0,0)))
    target = world.add('target', body)
    hit = world.raycast((0,0),(2,0),10,exclude=own)
    assert hit['body'] is target
    assert hit['distance'] > 0 and hit['point'][0] > 0
    assert hit['normal'][0] < 0
    assert world.raycast((0,10),(1,0),2) is None
    assert world.contacts == [] and world.contact_info == []


def test_off_center_impulse_rotates_only_unlocked_body():
    free = ph.Box(size=(2, 1), fixed_rotation=False)
    locked = ph.Box(size=(2, 1), fixed_rotation=True)
    free.apply_impulse((0, 1), (1, 0))
    locked.apply_impulse((0, 1), (1, 0))
    assert free.angular_velocity > 0
    assert locked.angular_velocity == 0
    world = ph.World(gravity=(0, 0), fixed_dt=0.1)
    world.add('free', free)
    angle = free.angle
    world.tick()
    assert free.angle > angle


def test_off_center_rotating_collision_and_simspec_reset():
    import frameCraftSim as sim
    world = ph.World(gravity=(0, 0), fixed_dt=0.01)
    target = world.add('target', ph.Box(size=(2, 1), fixed_rotation=False, restitution=0))
    incoming = world.add('incoming', ph.Circle(radius=0.25, position=(-1, 0.35), velocity=(2, 0), restitution=0))
    world.tick()
    assert target.angular_velocity != 0

    spec = {'schemaVersion':'0.1', 'world':{'gravity':[0,0], 'fixed_dt':0.1},
            'objects':[{'id':'crate','type':'box','size':[2,1],'fixed_rotation':False,
                        'angle':12,'angular_velocity':30,'angular_damping':0.1}]}
    model = sim.Simulation(spec)
    body = model.world.by_name['crate']
    model.world.tick()
    assert body.angle != 12
    model.reset()
    body = model.world.by_name['crate']
    assert body.angle == 12 and body.angular_velocity == 30


@pytest.mark.parametrize("angle", [0, 15])
def test_off_center_rotational_collision_does_not_increase_kinetic_energy(angle):
    world = ph.World(gravity=(0, 0), fixed_dt=1.0/120)
    box = world.add('box', ph.Box(position=(0, 0), size=(2, 1), angle=angle,
                                  mass=2, fixed_rotation=False, restitution=0.4, friction=0.2))
    ball = world.add('ball', ph.Circle(position=(-1.05, 0.35), velocity=(3, 0),
                                       radius=0.3, mass=0.5, fixed_rotation=False,
                                       restitution=0.4, friction=0.2))
    before = world.kinetic_energy()
    world.tick()
    assert box.angular_velocity != 0
    assert world.kinetic_energy() <= before + 1e-10


def test_dissipative_rotating_body_settles_without_energy_gain():
    world = ph.World(gravity=(0, -9.8), fixed_dt=1.0/120)
    world.add('floor', ph.Box(position=(0, -0.25), size=(8, 0.5), static=True,
                              restitution=0, friction=0.8))
    body = world.add('box', ph.Box(position=(0, 0.3), size=(1, 0.6),
                                   fixed_rotation=False, restitution=0, friction=0.7))
    for unused_step in range(1200):
        world.tick()
    assert world.kinetic_energy() == pytest.approx(0, abs=1e-9)
    assert body.speed() == pytest.approx(0, abs=1e-9)


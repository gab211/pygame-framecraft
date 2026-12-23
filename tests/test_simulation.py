import pytest

import frameCraftSim as sim
import frameCraftPhysics as ph


def make_spec(**overrides):
    spec = {
        "schemaVersion": "0.1",
        "world": {"gravity": [0, -10], "fixed_dt": 0.1, "max_steps": 4},
        "objects": [{"id": "ball", "type": "circle", "radius": 0.1,
                     "position": [0, 1], "velocity": [0, 0]}],
        "measurements": [{"id": "height", "source": "ball.y"}],
        "paused": False,
    }
    spec.update(overrides)
    return spec


def test_loads_valid_simspec_01():
    assert sim.validate(make_spec()) is True
    assert sim.Simulation(make_spec()).world.by_name["ball"].y == pytest.approx(1)


def test_parameter_binding_reads_and_updates_attribute_and_dictionary():
    class Settings(object):
        value = 1.25

    settings = Settings()
    binding = sim.ParameterBinding(settings, 'value', 0, 3, step=0.25, precision=2)
    assert binding.get() == pytest.approx(1.25)
    assert binding.change(2) == pytest.approx(1.75)
    assert settings.value == pytest.approx(1.75)

    values = {'value': 0.5}
    binding = sim.ParameterBinding(values, 'value', 0, 1, step=0.1, precision=1,
                                   unit='s')
    assert binding.set(0.8) == pytest.approx(0.8)
    assert values['value'] == pytest.approx(0.8)
    with pytest.raises(ValueError):
        binding.set(1.1)


def test_rejects_invalid_simspec_version():
    with pytest.raises(ValueError, match="Expected SimSpec"):
        sim.Simulation(make_spec(schemaVersion="9.9"))


def test_configured_measurement_reports_body_position():
    simulation = sim.Simulation(make_spec())
    assert simulation.measure()["height"] == pytest.approx(1)


def test_paused_update_does_not_advance_world():
    simulation = sim.Simulation(make_spec(paused=True))
    simulation.update(0.5)
    assert simulation.world.time == pytest.approx(0)
    assert simulation.world.by_name["ball"].y == pytest.approx(1)


def test_single_step_advances_once_and_remains_paused():
    simulation = sim.Simulation(make_spec(paused=True))
    simulation.single_step()
    assert simulation.paused is True
    assert simulation.world.time == pytest.approx(0.1)
    assert simulation.world.by_name["ball"].vy == pytest.approx(-1)


def test_reset_restores_initial_state_and_clears_elapsed_time():
    simulation = sim.Simulation(make_spec())
    simulation.update(0.2)
    assert simulation.world.time > 0
    simulation.reset()
    assert simulation.world.time == pytest.approx(0)
    assert simulation.world.by_name["ball"].y == pytest.approx(1)
    assert simulation.world.by_name["ball"].vy == pytest.approx(0)


def test_rotated_box_polygon_load_and_reset():
    spec=make_spec(objects=[{"id":"ball","type":"circle","radius":0.1,"position":[0,1]}]+
        [
        {"id":"ramp","type":"box","position":[0,5],"size":[6,0.4],"angle":-25,"static":True},
        {"id":"wedge","type":"polygon","position":[0,3],"vertices":[[-2,0],[2,0],[0,2]],"angle":10,"static":True}
    ])
    simulation=sim.Simulation(spec)
    ramp=simulation.world.by_name['ramp']; wedge=simulation.world.by_name['wedge']
    assert ramp.angle == -25
    assert wedge.shape == 'polygon' and wedge.angle == 10
    original=ph.world_vertices(wedge)
    simulation.reset()
    assert simulation.world.by_name['ramp'].angle == -25
    assert ph.world_vertices(simulation.world.by_name['wedge']) == original


def test_declarative_collision_sensor_variables_and_effect_coordinates():
    spec=make_spec(world={'gravity':[0,0],'fixed_dt':0.1},view={'scale':10,'origin':[100,200]},
        variables={'hits':{'default':0}},
        objects=[{'id':'wall','type':'box','size':[2,2],'static':True},
                 {'id':'ball','type':'circle','radius':0.5,'position':[-0.8,0],'velocity':[1,0]}],
        events=[{'on':'collision','phase':'begin','body':'ball','other':'wall','actions':[
            {'type':'addVariable','variable':'hits','amount':1},
            {'type':'effect','effect':'sparks','position':'contact'}]}])
    model=sim.Simulation(spec); calls=[]
    model.set_effect_handler(lambda name,pos,**kw:calls.append((name,pos,kw)))
    model.update(0.1)
    assert model.vars['hits']==1
    assert calls and calls[0][0]=='sparks'
    point=model.collision_events()[0]['contact'].point
    assert calls[0][1]==pytest.approx((100+point[0]*10,200-point[1]*10))
    model.update(0.1)
    assert model.vars['hits']==1


def test_declarative_effect_without_handler_is_skipped():
    model=sim.Simulation(make_spec(actions={'visual':[{'type':'effect','effect':'sparks'}]}))
    model.action('visual')


def test_entity_binding_accepts_core_compatible_entity_without_angle():
    class Entity(object):
        space='px'
    entity=Entity()
    ph.EntityBinding(ph.Box(angle=25),entity,scale=10,origin=(100,200))
    assert (entity.x,entity.y)==(100,200)
    assert not hasattr(entity,'angle')
def test_timer_pause_single_step_and_reset_lifecycle():
    spec=make_spec(world={'gravity':[0,0],'fixed_dt':0.1},variables={'count':{'default':0}},
        events=[{'on':'timer','after':0.1,'actions':[{'type':'addVariable','variable':'count','amount':1}]},
                {'on':'timer','after':0.1,'interval':0.2,'actions':[{'type':'addVariable','variable':'count','amount':10}]}])
    model=sim.Simulation(spec); model.update(0.1)
    assert model.vars['count']==11
    model.paused=True; model.update(1); assert model.vars['count']==11
    model.single_step(); assert model.vars['count']==11
    model.update(0.1); assert model.vars['count']==11
    model.reset(); assert model.vars['count']==0
    model.update(0.1); assert model.vars['count']==11


@pytest.mark.parametrize("vertices", [[], [[0,0],[1,0]], [[0,0],[2,0],[1,1],[1, -1]]])
def test_polygon_rejects_invalid_vertices(vertices):
    spec=make_spec(objects=[{"id":"bad","type":"polygon","vertices":vertices}])
    with pytest.raises(ValueError):
        sim.Simulation(spec)


def test_random_seed_reset_independence_and_simspec():
    spec=make_spec(seed=42,randomSources={'die':{'values':[1,2,3,4,5,6]},
        'symbols':{'values':['a','b'],'weights':[1,0]}},
        variables={'result':{'default':0}},actions={'roll':[{'type':'sampleRandom','source':'die','variable':'result'}]})
    a=sim.Simulation(spec); b=sim.Simulation(spec)
    seq=[a.random_int(1,100) for _ in range(4)]
    assert seq==[b.random_int(1,100) for _ in range(4)]
    assert a.choose(['a','b'],[1,0])=='a'
    a.reset(); a.action('roll'); result=a.vars['result']; a.reset(); a.action('roll')
    assert a.vars['result']==result
    c=sim.Simulation(spec); d=sim.Simulation(spec)
    assert c.random_int(1,100)==d.random_int(1,100)


def test_random_fallback_loads_and_resets_without_random_class(monkeypatch):
    monkeypatch.delattr(sim.random, 'Random', raising=False)
    simulation=sim.Simulation(make_spec(seed=42))
    first=simulation.random.random()
    simulation.reset()
    assert simulation.random.random()==first


def test_random_fallback_is_simulation_local_and_supports_operations(monkeypatch):
    monkeypatch.delattr(sim.random, 'Random', raising=False)
    spec=make_spec(seed=123)
    a=sim.Simulation(spec); b=sim.Simulation(spec)
    sequence=[a.random_float(),a.random_int(1,10),a.choose(['x','y','z'])]
    assert sequence==[b.random_float(),b.random_int(1,10),b.choose(['x','y','z'])]
    assert a.random is not b.random
    assert 0.0 <= sequence[0] < 1.0
    assert 1 <= sequence[1] <= 10
    assert sequence[2] in ['x','y','z']


def test_statistics_known_values_histogram_and_reset():
    stats=sim.Statistics()
    for value in [1,2,2,3]: stats.add(value)
    result=stats.result()
    assert result['count']==4 and result['sum']==8
    assert result['min']==1 and result['max']==3 and result['mean']==2
    assert result['variance']==0.5 and result['standard_deviation']==pytest.approx(0.70710678)
    assert result['frequencies']=={1:1,2:2,3:1}
    assert stats.histogram([0,2,4])==[1,3]
    stats.reset(); assert stats.result()['count']==0 and stats.result()['mean'] is None
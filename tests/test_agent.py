import pytest

import frameCraftSim as sim
from frameCraftAgent import AgentComparison, AgentEnvironment


def make_simulation():
    return sim.Simulation({
        'schemaVersion': '0.1',
        'world': {'gravity': [0, -10], 'fixed_dt': 0.1, 'max_steps': 4},
        'objects': [{'id': 'ball', 'type': 'circle', 'radius': 0.1,
                     'position': [0, 1], 'velocity': [0, 0]}],
        'variables': {'command': {'default': 0}},
        'measurements': [{'id': 'height', 'source': 'ball.y'}],
        'actions': {'mark': [{'type': 'setVariable', 'variable': 'command',
                              'value': 1}]},
        'seed': 17,
        'paused': False,
    })


def test_agent_reset_observe_measure_and_single_tick():
    simulation = make_simulation()
    env = AgentEnvironment(simulation, ['mark'], ['height', 'time'],
                           ['command', 'height'])

    initial = env.reset(seed=23)
    assert initial == {'height': pytest.approx(1), 'time': 0}
    assert simulation.seed == 23
    assert simulation.paused is True
    assert env.measure() == {'command': 0, 'height': pytest.approx(1)}

    after = env.step('mark')
    assert simulation.world.time == pytest.approx(0.1)
    assert simulation.paused is True
    assert after['time'] == pytest.approx(0.1)
    assert env.measure()['command'] == 1
    assert env.action('mark') is True


def test_agent_rejects_invalid_actions_and_active_experiment_without_mutation():
    simulation = make_simulation()
    env = AgentEnvironment(simulation, ['mark'], ['time'], ['command'])
    env.reset()
    initial_time = simulation.world.time
    initial_command = simulation.vars['command']
    initial_ticks = simulation._ticks

    with pytest.raises(ValueError):
        env.action('not_allowed')
    with pytest.raises(ValueError):
        env.step('not_allowed')
    assert simulation.world.time == initial_time
    assert simulation.vars['command'] == initial_command
    assert simulation._ticks == initial_ticks

    series = sim.ExperimentSeries().repeat(1, seed=30)
    assert series.run(simulation, duration=0.1, measure=['time'])
    state = (simulation.world, simulation.seed, simulation.paused,
             simulation._ticks, simulation.vars['command'])

    with pytest.raises(RuntimeError):
        env.reset()
    with pytest.raises(RuntimeError):
        env.action('mark')
    with pytest.raises(RuntimeError):
        env.step('mark')
    assert (simulation.world, simulation.seed, simulation.paused,
            simulation._ticks, simulation.vars['command']) == state
    assert env.observe() == {'time': 0}
    assert env.measure() == {'command': 0}

    series.stop()


def test_agent_multi_tick_matches_individual_steps_and_calls_action_once():
    single = make_simulation()
    multi = make_simulation()
    single_env = AgentEnvironment(single, ['mark'], ['height', 'time'], ['command'])
    multi_env = AgentEnvironment(multi, ['mark'], ['height', 'time'], ['command'])
    single_env.reset(seed=41)
    multi_env.reset(seed=41)

    for unused in range(3):
        single_env.step('mark')
    calls = []
    original_action = multi.action

    def counted_action(name):
        calls.append(name)
        return original_action(name)

    multi.action = counted_action
    result = multi_env.step('mark', ticks=3)

    assert calls == ['mark']
    assert result == single_env.observe()
    assert multi_env.measure() == single_env.measure()
    assert multi_env.run_info()['ticks'] == 3


def test_agent_advance_until_run_info_and_reset():
    simulation = make_simulation()
    env = AgentEnvironment(simulation, ['mark'], ['height', 'time'], ['command'])
    env.reset(seed=29)

    seen = []

    def stop_after_two(observation):
        seen.append(observation['time'])
        return len(seen) == 2

    assert env.advance(5, until=stop_after_two) == 2
    assert seen == [pytest.approx(0.1), pytest.approx(0.2)]
    assert simulation.paused is True
    assert env.run_info() == {'seed': 29, 'ticks': 2, 'parameters': {}}

    env.step('mark', ticks=3)
    assert env.run_info()['ticks'] == 5
    info = env.run_info()
    info['parameters']['changed'] = 1
    assert 'changed' not in env.run_info()['parameters']

    env.reset(seed=31)
    assert env.run_info() == {'seed': 31, 'ticks': 0, 'parameters': {}}

    for invalid in (0, -1, 1.5, True, '2'):
        before = simulation._ticks
        with pytest.raises(ValueError):
            env.step('mark', ticks=invalid)
        assert simulation._ticks == before


def test_agent_goal_score_metrics_and_reset():
    simulation = make_simulation()
    env = AgentEnvironment(simulation, ['mark'], ['time'], ['command', 'height'])
    env.configure_evaluation(goal=lambda observations, metrics: observations['time'] >= 0.2,
                             evaluate=lambda observations, metrics: metrics['command'] + 5)
    env.configure_metrics({'height': {'unit': 'm', 'direction': 'minimize'}})
    env.reset()

    result = env.step('mark', ticks=4)
    assert result['time'] == pytest.approx(0.2)
    assert env.result()['status'] == 'success'
    assert env.result()['ticks'] == 2
    assert env.result()['score'] == 6
    assert env.result()['metrics']['command'] == 1
    assert env.metric_info()['height']['unit'] == 'm'

    env.reset()
    assert env.result()['status'] == 'running'
    assert env.result()['ticks'] == 0
    assert env.result()['score'] is None


def test_agent_distinguishes_failure_timeout_stopped_and_blocks_steps():
    cases = [('failure', {'failure': lambda observations, metrics: True}),
             ('timeout', {'max_ticks': 1}), ('stopped', {})]
    for expected, config in cases:
        simulation = make_simulation()
        env = AgentEnvironment(simulation, ['mark'], ['time'], ['height'])
        env.configure_evaluation(**config)
        env.reset()
        if expected == 'stopped':
            env.stop()
        else:
            env.advance(3)
        assert env.result()['status'] == expected
        with pytest.raises(RuntimeError):
            env.step('mark')
        with pytest.raises(RuntimeError):
            env.advance(1)


def test_agent_trace_records_reason_snapshots_actual_ticks_and_status_once():
    simulation = make_simulation()
    env = AgentEnvironment(simulation, ['mark'], ['time'], ['command'])
    env.configure_trace(enabled=True)
    env.configure_evaluation(goal=lambda observations, metrics: observations['time'] >= 0.2)
    env.reset()

    env.step('mark', ticks=4, reason='Mehrere Ticks prüfen den Abschluss.')
    entries = env.trace()
    assert len(entries) == 1
    assert entries[0] == {
        'index': 1, 'tick_start': 0, 'tick_end': 2, 'ticks': 2,
        'action': 'mark', 'reason': 'Mehrere Ticks prüfen den Abschluss.',
        'observations_before': {'time': 0},
        'observations_after': {'time': pytest.approx(0.2)},
        'metrics_before': {'command': 0}, 'metrics_after': {'command': 1},
        'status': 'success'}

    env.reset()
    env.action('mark', reason='Aktion ohne Physikschritt.')
    assert len(env.trace()) == 1
    assert env.trace()[0]['ticks'] == 0


def test_agent_trace_limit_copies_disable_and_reset():
    simulation = make_simulation()
    env = AgentEnvironment(simulation, ['mark'], ['time'], ['command'])
    env.configure_trace(enabled=True, limit=2)
    env.reset()
    env.action('mark')
    env.action('mark')
    env.action('mark')

    entries = env.trace()
    assert [entry['index'] for entry in entries] == [2, 3]
    info = env.trace_info()
    assert info == {'enabled': True, 'limit': 2, 'count': 2, 'total': 3,
                    'dropped': 1, 'truncated': True}
    entries[0]['metrics_before']['command'] = 999
    info['count'] = 999
    assert env.trace()[0]['metrics_before']['command'] == 1
    assert env.trace_info()['count'] == 2

    env.configure_trace(enabled=False, limit=2)
    env.action('mark')
    assert len(env.trace()) == 2
    env.reset()
    assert env.trace() == []
    assert env.trace_info() == {'enabled': False, 'limit': 2, 'count': 0,
                               'total': 0, 'dropped': 0, 'truncated': False}


def test_agent_comparison_runs_strategies_with_shared_seeds_and_budget():
    simulation = make_simulation()
    env = AgentEnvironment(simulation, ['mark'], ['time'], ['command', 'height'])
    comparison = AgentComparison(env)
    comparison.add('fixed', lambda observations: 'mark')
    comparison.add('adaptive', lambda observations: {'action': 'mark', 'reason': 'test'})

    results = comparison.run([11, 12], max_ticks=5, decision_ticks=2)
    assert len(results) == 4
    assert [(item['strategy'], item['seed']) for item in results] == [
        ('fixed', 11), ('fixed', 12), ('adaptive', 11), ('adaptive', 12)]
    assert all(item['ticks'] == 5 and item['decisions'] == 3 for item in results)
    assert all(item['status'] == 'timeout' for item in results)
    summary = comparison.summary()
    assert summary['fixed']['trials'] == 2
    assert summary['fixed']['timeout'] == 2
    assert summary['fixed']['ticks_mean'] == 5
    assert summary['adaptive']['metrics']['command']['mean'] == 1


def test_agent_comparison_reproducibility_strategy_reset_and_goal_completion():
    class StatefulStrategy(object):
        def __init__(self):
            self.calls = 0
            self.resets = 0

        def reset(self):
            self.calls = 0
            self.resets += 1

        def __call__(self, observations):
            self.calls += 1
            return 'mark'

    simulation = make_simulation()
    env = AgentEnvironment(simulation, ['mark'], ['time'], ['command'])
    env.configure_evaluation(goal=lambda observations, metrics:
                             observations['time'] >= 0.2)
    strategy = StatefulStrategy()
    comparison = AgentComparison(env)
    comparison.add('stateful', strategy)
    first = comparison.run([9, 9], max_ticks=10, decision_ticks=3)
    second = comparison.run([9, 9], max_ticks=10, decision_ticks=3)

    assert first == second
    assert strategy.resets == 4
    assert all(item['status'] == 'success' and item['ticks'] == 2
               and item['decisions'] == 1 for item in second)
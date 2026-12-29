"""Optional agent-facing adapter for frameCraft simulations."""


import math

import frameCraftSim


try:
    string_types = (basestring,)
    integer_types = (int, long)
except NameError:
    string_types = (str,)
    integer_types = (int,)


def _is_scalar(value):
    if value is None or isinstance(value, (bool,) + integer_types + (float,) + string_types):
        return True
    return False


def _copy_json_value(value):
    if isinstance(value, dict):
        return dict((key, _copy_json_value(item))
                    for key, item in value.items())
    if isinstance(value, (list, tuple)):
        return [_copy_json_value(item) for item in value]
    return value


class AgentEnvironment(object):
    """Expose explicitly selected observations, metrics and actions."""

    def __init__(self, simulation, actions, observations=None, metrics=None):
        if simulation is None or not callable(getattr(simulation, 'measure', None)):
            raise ValueError('simulation must provide measure()')
        if not callable(getattr(simulation, 'action', None)):
            raise ValueError('simulation must provide action()')
        if not callable(getattr(simulation, 'reset', None)):
            raise ValueError('simulation must provide reset()')
        if not callable(getattr(simulation, 'single_step', None)):
            raise ValueError('simulation must provide single_step()')
        if not isinstance(actions, (list, tuple)):
            raise ValueError('actions must be a list or tuple')

        self.simulation = simulation
        self._seed = simulation.seed
        self._ticks = 0
        self._parameters = dict(simulation.parameters)
        self._actions = self._copy_names(actions, 'actions')
        self._observations = self._copy_names(observations, 'observations')
        self._metrics = self._copy_names(metrics, 'metrics')
        self._evaluation = {'goal': None, 'failure': None,
                            'evaluate': None, 'max_ticks': None}
        self._metric_metadata = {}
        self._status = 'running'
        self._score = None
        self._trace_enabled = False
        self._trace_limit = 500
        self._trace_entries = []
        self._trace_total = 0
        self._trace_dropped = 0

        available_actions = simulation.spec.get('actions', {})
        for name in self._actions:
            if name not in available_actions:
                raise ValueError('Unknown simulation action: ' + str(name))
            for operation in available_actions[name]:
                if operation.get('type') == 'step':
                    raise ValueError('Agent actions cannot contain a step operation')

        available_fields = simulation.measure()
        for name in self._observations + self._metrics:
            if name not in available_fields:
                raise ValueError('Unknown simulation field: ' + str(name))
            if not _is_scalar(available_fields[name]):
                raise ValueError('Simulation field must be scalar: ' + str(name))

    def _copy_names(self, names, label):
        if names is None:
            return []
        if not isinstance(names, (list, tuple)):
            raise ValueError(label + ' must be a list or tuple')
        copied = list(names)
        for name in copied:
            if not isinstance(name, string_types):
                raise ValueError(label + ' names must be strings')
        if len(set(copied)) != len(copied):
            raise ValueError(label + ' names must be unique')
        return copied

    def _ensure_no_active_experiment(self):
        experiment = getattr(self.simulation, '_experiment', None)
        if experiment is not None and (experiment.running() or experiment.paused()):
            raise RuntimeError('Agent actions are unavailable during an active experiment')

    def _selected_values(self, names):
        values = self.simulation.measure()
        result = {}
        for name in names:
            value = values[name]
            if not _is_scalar(value):
                raise ValueError('Simulation field must be scalar: ' + str(name))
            result[name] = value
        return result

    def reset(self, seed=None):
        self._ensure_no_active_experiment()
        if seed is not None and (isinstance(seed, bool) or not isinstance(seed, integer_types)):
            raise ValueError('seed must be an integer or None')
        self.simulation.seed = self._seed if seed is None else seed
        self.simulation.reset()
        self.simulation.paused = True
        self._ticks = 0
        self._status = 'running'
        self._score = None
        self.clear_trace()
        self._parameters = dict(self.simulation.parameters)
        self._seed = self.simulation.seed
        return self.observe()

    def run_info(self):
        return {'seed': self._seed, 'ticks': self._ticks,
                'parameters': dict(self._parameters)}

    def configure_evaluation(self, goal=None, failure=None, evaluate=None,
                             max_ticks=None):
        for callback in (goal, failure, evaluate):
            if callback is not None and not callable(callback):
                raise ValueError('evaluation callbacks must be callable or None')
        if max_ticks is not None:
            self._validate_ticks(max_ticks)
        self._evaluation = {'goal': goal, 'failure': failure,
                            'evaluate': evaluate, 'max_ticks': max_ticks}

    def configure_metrics(self, metadata):
        if not isinstance(metadata, dict):
            raise ValueError('metric metadata must be a dictionary')
        copied = {}
        for name, info in metadata.items():
            if name not in self._metrics:
                raise ValueError('Metric is not allowed: ' + str(name))
            if not isinstance(info, dict):
                raise ValueError('metric metadata must be a dictionary')
            direction = info.get('direction', 'neutral')
            if direction not in ('minimize', 'maximize', 'neutral'):
                raise ValueError('unsupported metric direction')
            item = dict(info)
            item['direction'] = direction
            copied[name] = item
        self._metric_metadata = copied

    def metric_info(self):
        return dict((name, dict(info))
                    for name, info in self._metric_metadata.items())

    def configure_trace(self, enabled=True, limit=500):
        if not isinstance(enabled, bool):
            raise ValueError('enabled must be a boolean')
        if (isinstance(limit, bool) or not isinstance(limit, integer_types) or
                limit <= 0):
            raise ValueError('limit must be a positive integer')
        self._trace_enabled = enabled
        self._trace_limit = limit
        while len(self._trace_entries) > limit:
            del self._trace_entries[0]
            self._trace_dropped += 1

    def trace(self):
        return [_copy_json_value(entry) for entry in self._trace_entries]

    def trace_info(self):
        return {'enabled': self._trace_enabled, 'limit': self._trace_limit,
                'count': len(self._trace_entries), 'total': self._trace_total,
                'dropped': self._trace_dropped,
                'truncated': self._trace_dropped > 0}

    def clear_trace(self):
        self._trace_entries = []
        self._trace_total = 0
        self._trace_dropped = 0

    def _trace_snapshot(self):
        if not self._trace_enabled:
            return None
        return (self._ticks, self.observe(), self.measure())

    def _record_trace(self, name, reason, before, ticks):
        if before is None:
            return
        tick_start, observations_before, metrics_before = before
        self._trace_total += 1
        self._trace_entries.append({
            'index': self._trace_total,
            'tick_start': tick_start,
            'tick_end': self._ticks,
            'ticks': ticks,
            'action': name,
            'reason': reason,
            'observations_before': observations_before,
            'observations_after': self.observe(),
            'metrics_before': metrics_before,
            'metrics_after': self.measure(),
            'status': self._status,
        })
        if len(self._trace_entries) > self._trace_limit:
            del self._trace_entries[0]
            self._trace_dropped += 1

    def is_done(self):
        return self._status != 'running'

    def stop(self):
        if not self.is_done():
            self._finish('stopped')
        return self.is_done()

    def _finish(self, status):
        if self.is_done():
            return
        self._status = status
        self._score = None
        evaluate = self._evaluation['evaluate']
        if evaluate is not None:
            score = evaluate(self.observe(), self.measure())
            if isinstance(score, bool) or not isinstance(score, integer_types + (float,)):
                raise ValueError('evaluation score must be a finite number')
            if math.isnan(score) or math.isinf(score):
                raise ValueError('evaluation score must be a finite number')
            self._score = score

    def result(self):
        return {'status': self._status, 'done': self.is_done(),
                'score': self._score, 'ticks': self._ticks,
                'seed': self._seed, 'parameters': dict(self._parameters),
                'metrics': self.measure(), 'observations': self.observe()}

    def _ensure_running(self):
        if self.is_done():
            raise RuntimeError('Agent run has already finished')

    def _check_completion(self):
        observations = self.observe()
        metrics = self.measure()
        failure = self._evaluation['failure']
        goal = self._evaluation['goal']
        if failure is not None and failure(observations, metrics):
            self._finish('failure')
        elif goal is not None and goal(observations, metrics):
            self._finish('success')
        elif (self._evaluation['max_ticks'] is not None and
              self._ticks >= self._evaluation['max_ticks']):
            self._finish('timeout')

    def observe(self):
        return self._selected_values(self._observations)

    def _apply_action(self, name):
        self._ensure_running()
        self._ensure_no_active_experiment()
        if name not in self._actions:
            raise ValueError('Action is not allowed: ' + str(name))
        if name not in self.simulation.spec.get('actions', {}):
            raise ValueError('Unknown simulation action: ' + str(name))
        self.simulation.action(name)
        return True

    def action(self, name, reason=None):
        before = self._trace_snapshot()
        result = self._apply_action(name)
        self._record_trace(name, reason, before, 0)
        return result

    def measure(self):
        return self._selected_values(self._metrics)

    def _validate_ticks(self, ticks):
        if isinstance(ticks, bool) or not isinstance(ticks, integer_types) or ticks <= 0:
            raise ValueError('ticks must be a positive integer')

    def _run_ticks(self, ticks, until=None):
        executed = 0
        original_sync = self.simulation.sync
        try:
            self.simulation.sync = lambda: None
            while executed < ticks:
                self.simulation.single_step()
                executed += 1
                self._ticks += 1
                self._check_completion()
                if self.is_done():
                    break
                if until is not None and until(self.observe()):
                    break
        finally:
            self.simulation.sync = original_sync
            self.simulation.paused = True
            self.simulation.sync()
        return executed

    def step(self, action, ticks=1, reason=None):
        self._ensure_running()
        self._validate_ticks(ticks)
        self._ensure_no_active_experiment()
        before = self._trace_snapshot()
        self._apply_action(action)
        executed = self._run_ticks(ticks)
        self._record_trace(action, reason, before, executed)
        return self.observe()

    def advance(self, ticks, until=None):
        self._ensure_running()
        self._validate_ticks(ticks)
        if until is not None and not callable(until):
            raise ValueError('until must be callable or None')
        self._ensure_no_active_experiment()
        return self._run_ticks(ticks, until)


class AgentComparison(object):
    """Run registered strategies under identical seeds and tick budgets."""

    def __init__(self, environment):
        if not isinstance(environment, AgentEnvironment):
            raise ValueError('environment must be an AgentEnvironment')
        self.environment = environment
        self._strategies = []
        self._results = []

    def add(self, name, strategy):
        if not isinstance(name, string_types) or not name.strip():
            raise ValueError('strategy name must be a non-empty string')
        if any(existing == name for existing, unused in self._strategies):
            raise ValueError('strategy names must be unique')
        if not callable(strategy):
            raise ValueError('strategy must be callable')
        self._strategies.append((name, strategy))

    def clear(self):
        self._results = []

    def _run_trial(self, name, strategy, seed, max_ticks, decision_ticks):
        env = self.environment
        evaluation = dict(env._evaluation)
        env._evaluation['max_ticks'] = (max_ticks if evaluation['max_ticks'] is None
                                        else min(max_ticks, evaluation['max_ticks']))
        decisions = 0
        try:
            env.reset(seed=seed)
            if env.is_done():
                result = env.result()
                result['strategy'] = name
                result['decisions'] = 0
                return result
            reset = getattr(strategy, 'reset', None)
            if callable(reset):
                reset()
            while not env.is_done() and env.run_info()['ticks'] < max_ticks:
                observations = _copy_json_value(env.observe())
                choice = strategy(observations)
                reason = None
                if isinstance(choice, dict):
                    reason = choice.get('reason')
                    choice = choice.get('action')
                if not isinstance(choice, string_types):
                    raise ValueError('strategy must return an action name or dictionary')
                remaining = max_ticks - env.run_info()['ticks']
                env.step(choice, ticks=min(decision_ticks, remaining), reason=reason)
                decisions += 1
            result = env.result()
            if result['status'] == 'running':
                result['status'] = 'timeout'
            result['strategy'] = name
            result['decisions'] = decisions
            return result
        except Exception as error:
            raise RuntimeError('Strategy %s with seed %s failed: %s' %
                               (name, seed, error))
        finally:
            env._evaluation = evaluation

    def run(self, seeds, max_ticks, decision_ticks):
        if not self._strategies:
            raise ValueError('at least one strategy is required')
        if not isinstance(seeds, (list, tuple)) or not seeds:
            raise ValueError('seeds must be a non-empty list or tuple')
        for seed in seeds:
            if isinstance(seed, bool) or not isinstance(seed, integer_types):
                raise ValueError('seeds must be integers')
        self.environment._validate_ticks(max_ticks)
        self.environment._validate_ticks(decision_ticks)
        self._results = []
        self.environment._ensure_no_active_experiment()
        for name, strategy in self._strategies:
            for seed in seeds:
                self._results.append(self._run_trial(
                    name, strategy, seed, max_ticks, decision_ticks))
        return self.results()

    def results(self):
        return [_copy_json_value(result) for result in self._results]

    def summary(self):
        grouped = {}
        for name, unused in self._strategies:
            grouped[name] = []
        for result in self._results:
            grouped[result['strategy']].append(result)
        output = {}
        for name, trials in grouped.items():
            counts = dict((status, sum(1 for trial in trials
                                       if trial['status'] == status))
                          for status in ('success', 'failure', 'timeout', 'stopped'))
            tick_stats = frameCraftSim.Statistics()
            for trial in trials:
                if trial['status'] == 'stopped':
                    continue
                tick_stats.add(trial['ticks'])
            scores = frameCraftSim.Statistics()
            for trial in trials:
                if trial['status'] == 'stopped':
                    continue
                if trial['score'] is not None:
                    scores.add(trial['score'])
            metric_stats = {}
            metric_names = set()
            for trial in trials:
                if trial['status'] == 'stopped':
                    continue
                metric_names.update(trial['metrics'].keys())
            for metric in metric_names:
                stats = frameCraftSim.Statistics()
                for trial in trials:
                    if trial['status'] == 'stopped':
                        continue
                    value = trial['metrics'].get(metric)
                    if isinstance(value, integer_types + (float,)) and not isinstance(value, bool):
                        stats.add(value)
                if stats.count:
                    values = stats.result()
                    metric_stats[metric] = {'min': values['min'], 'max': values['max'],
                                            'mean': values['mean']}
            score_result = scores.result()
            output[name] = {
                'trials': len(trials), 'success': counts['success'],
                'failure': counts['failure'], 'timeout': counts['timeout'],
                'stopped': counts['stopped'],
                'ticks_mean': tick_stats.result()['mean'],
                'score': {'min': score_result['min'], 'max': score_result['max'],
                          'mean': score_result['mean']} if scores.count else None,
                'metrics': metric_stats}
        return output
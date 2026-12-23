# frameCraftSim - Simulation Framework / SimSpec 0.1
# Build. Simulate. Explore.
"""Declarative simulation runtime; uses only public frameCraft hooks.
Pass JSON-compatible dictionaries; JSON parsing is optional on the host.
"""
import math
import random
import frameCraftPhysics as ph

try:
    basestring
except NameError:
    basestring = str

SCHEMA_VERSION = '0.1'


class _ParkMillerRandom(object):
    """Small private RNG for Python hosts without random.Random."""
    _MODULUS = 2147483647
    _MULTIPLIER = 16807

    def __init__(self, seed=None):
        if seed is None:
            seed = 1
        try:
            seed = int(seed)
        except (TypeError, ValueError, OverflowError):
            seed = sum([ord(character) for character in str(seed)])
        self.state = seed % (self._MODULUS - 1) + 1

    def random(self):
        self.state = (self.state * self._MULTIPLIER) % self._MODULUS
        return (self.state - 1) / float(self._MODULUS - 1)

    def randint(self, low, high):
        return low + int(self.random() * (high - low + 1))

    def choice(self, values):
        if not values:
            raise IndexError('Cannot choose from an empty sequence')
        return values[int(self.random() * len(values))]


def _random_factory(seed):
    random_class = getattr(random, 'Random', None)
    if random_class is not None:
        return random_class(seed)
    return _ParkMillerRandom(seed)


def _validate_callback_fields(callback, fields):
    if not callable(callback):
        raise ValueError('callback must be callable')
    pairs = []
    if isinstance(fields, dict):
        if any(not isinstance(source, basestring) or not source for source in fields):
            raise ValueError('Field names must be non-empty strings')
        sources = list(fields.keys())
        sources.sort()
        for source in sources:
            pairs.append((source, fields[source]))
    elif isinstance(fields, (list, tuple)):
        for source in fields:
            pairs.append((source, source))
    else:
        raise ValueError('fields must be a list, tuple, or dictionary')
    outputs = []
    for source, output_name in pairs:
        if not isinstance(source, basestring) or not source or not isinstance(output_name, basestring) or not output_name:
            raise ValueError('Field names must be non-empty strings')
        if output_name in outputs:
            raise ValueError('Output field names must be unique')
        outputs.append(output_name)
    return list(pairs)


def _transfer_numeric(callback, fields, resolve):
    for source, output_name in fields:
        exists, value = resolve(source)
        if not exists:
            continue
        if isinstance(value, bool):
            value = 1 if value else 0
        elif not isinstance(value, (int, float)):
            continue
        if isinstance(value, float) and (math.isnan(value) or math.isinf(value)):
            continue
        callback(output_name, value)


class Statistics(object):
    """Incremental numeric stats; variance is population variance (Welford)."""
    def __init__(self):
        self.reset()

    def reset(self):
        self.count=0; self.total=0.0; self.minimum=None; self.maximum=None
        self._mean=0.0; self._m2=0.0; self.frequencies={}

    def add(self,value):
        value=ph.number(value,'observation')
        self.count+=1; self.total+=value
        self.minimum=value if self.minimum is None else min(self.minimum,value)
        self.maximum=value if self.maximum is None else max(self.maximum,value)
        delta=value-self._mean; self._mean+=delta/self.count
        self._m2+=delta*(value-self._mean)
        self.frequencies[value]=self.frequencies.get(value,0)+1
        return self

    def count_value(self,value):
        self.frequencies[value]=self.frequencies.get(value,0)+1

    def result(self):
        n=self.count
        return {'count':n,'sum':self.total,'min':self.minimum,'max':self.maximum,
                'mean':self._mean if n else None,'variance':self._m2/n if n else None,
                'standard_deviation':math.sqrt(self._m2/n) if n else None,
                'frequencies':dict(self.frequencies),
                'relative_frequencies':dict([(k,v/float(sum(self.frequencies.values()))) for k,v in self.frequencies.items()]) if self.frequencies else {}}

    def histogram(self,edges):
        if len(edges)<2 or any(edges[i]>=edges[i+1] for i in range(len(edges)-1)):
            raise ValueError('Histogram edges must be strictly increasing')
        bins=[0]*(len(edges)-1)
        for value,count in self.frequencies.items():
            for i in range(len(bins)):
                if edges[i] <= value < edges[i+1] or (i==len(bins)-1 and value==edges[i+1]):
                    bins[i]+=count; break
        return bins


class ExperimentSeries(object):
    """Plan bounded parameter trials and store independent result snapshots."""
    def __init__(self, limit=1000):
        self._validate_integer(limit, 'limit', positive=True)
        self._trials = []
        self._results = []
        self._index = 0
        self.limit = limit
        self._simulation = None
        self._state = 'idle'
        self._duration = None
        self._measure_names = None
        self._until = None
        self._evaluate = None
        self._base_parameters = None
        self._base_seed = None
        self._trial_active = False
        self._trial_world = None
        self._trial_start_time = None
        self._result_callback = None
        self._result_fields = []

    def bind_results(self, callback, fields):
        self._result_fields = _validate_callback_fields(callback, fields)
        self._result_callback = callback
        return self

    def unbind_results(self):
        self._result_callback = None
        self._result_fields = []
        return self

    def _active(self):
        return self._state in ('running', 'paused')

    def _ensure_idle(self):
        if self._active() or self._state == 'finished':
            raise ValueError('Cannot change an active experiment plan')

    def _validate_integer(self, value, name, positive=False):
        if isinstance(value, bool) or not isinstance(value, int) or (positive and value <= 0):
            raise ValueError(name+' must be a positive integer' if positive else name+' must be an integer')

    def _value(self, value, name):
        if value is None or isinstance(value, (basestring, bool, int)):
            return value
        if isinstance(value, float):
            if math.isnan(value) or math.isinf(value):
                raise ValueError(name+' must be finite')
            return value
        raise ValueError(name+' must be a supported scalar value')

    def _values(self, values):
        copied = {}
        for name, value in values.items():
            if not isinstance(name, basestring):
                raise ValueError('Result names must be strings')
            copied[name] = self._value(value, str(name))
        return copied

    def _seed(self, parameters):
        copied = self._values(parameters)
        seed = copied.pop('seed', None)
        if seed is not None:
            self._validate_integer(seed, 'seed')
        return seed, copied

    def _room(self, amount):
        if len(self._trials) + amount > self.limit:
            raise ValueError('Experiment limit exceeded')

    def _append(self, seed, parameters):
        self._trials.append({'run':len(self._trials)+1, 'seed':seed,
                             'parameters':dict(parameters)})

    def add(self, **parameters):
        self._ensure_idle()
        self._room(1)
        seed, values = self._seed(parameters)
        self._append(seed, values)
        return self

    def sweep(self, name, start, stop, step, **parameters):
        self._ensure_idle()
        if not isinstance(name, basestring) or not name or name == 'seed':
            raise ValueError('Invalid sweep parameter name')
        start = self._value(start, 'start')
        stop = self._value(stop, 'stop')
        step = self._value(step, 'step')
        if isinstance(start, bool) or not isinstance(start, (int, float)) or isinstance(stop, bool) or not isinstance(stop, (int, float)) or isinstance(step, bool) or not isinstance(step, (int, float)):
            raise ValueError('Sweep bounds and step must be numeric')
        if step == 0 or (start < stop and step < 0) or (start > stop and step > 0):
            raise ValueError('Invalid sweep step direction')
        seed, values = self._seed(parameters)
        if name in values:
            raise ValueError('Sweep name conflicts with a parameter')
        if start == stop:
            count = 1
        else:
            distance = (stop - start) / float(step)
            if distance < 0:
                raise ValueError('Invalid sweep step direction')
            nearest = int(round(distance))
            tolerance = 1e-10 * max(1.0, abs(distance))
            count = nearest + 1 if abs(distance - nearest) <= tolerance else int(math.floor(distance)) + 1
        self._room(count)
        for index in range(count):
            row = dict(values)
            row[name] = start + index * step
            self._append(seed, row)
        return self

    def repeat(self, count, seed=None, **parameters):
        self._ensure_idle()
        self._validate_integer(count, 'count', positive=True)
        if seed is not None:
            self._validate_integer(seed, 'seed')
        values = self._values(parameters)
        if 'seed' in values:
            raise ValueError('seed must be supplied separately')
        self._room(count)
        for index in range(count):
            self._append(None if seed is None else seed + index, values)
        return self

    def count(self):
        return len(self._trials)

    def completed(self):
        return len(self._results)

    def progress(self):
        return 0.0 if not self._trials else self.completed() / float(self.count())

    def current(self):
        if self._index >= len(self._trials):
            return None
        trial = self._trials[self._index]
        return {'run':trial['run'], 'seed':trial['seed'],
                'parameters':dict(trial['parameters'])}

    def record(self, **values):
        trial = self.current()
        if trial is None:
            return False
        result_values = self._values(values)
        self._results.append({'run':trial['run'], 'seed':trial['seed'],
                              'parameters':dict(trial['parameters']),
                              'values':result_values})
        self._index += 1
        if self._result_callback is not None:
            self._transfer_result(self._results[-1])
        return True

    def _transfer_result(self, result):
        _transfer_numeric(self._result_callback, self._result_fields,
                          lambda name: self._resolve(result, name))

    def run(self, simulation, duration, measure=None, until=None, evaluate=None):
        if isinstance(duration, bool):
            raise ValueError('duration must be finite and positive')
        try:
            duration = float(duration)
        except (TypeError, ValueError, OverflowError):
            raise ValueError('duration must be finite and positive')
        if math.isnan(duration) or math.isinf(duration) or duration <= 0:
            raise ValueError('duration must be finite and positive')
        if measure is not None and not isinstance(measure, (list, tuple)):
            raise ValueError('measure must be a list or tuple')
        if until is not None and not callable(until):
            raise ValueError('until must be callable')
        if evaluate is not None and not callable(evaluate):
            raise ValueError('evaluate must be callable')
        if self._active() or self._state == 'finished' or simulation._experiment is not None:
            return False
        if self._state == 'finished':
            return False
        if not self._trials:
            return False
        names = None
        if measure is not None:
            names = list(measure)
            supported = set(['time'])
            supported.update(simulation.vars.keys())
            supported.update([item['id'] for item in simulation.spec.get('measurements', [])])
            for name in names:
                if not isinstance(name, basestring) or name not in supported:
                    raise ValueError('Unknown measurement: '+str(name))
                if name in simulation.parameters:
                    continue
                if name != 'time' and name not in simulation.vars:
                    definitions = [item for item in simulation.spec.get('measurements', []) if item['id'] == name]
                    if not definitions:
                        if name not in simulation.parameters:
                            raise ValueError('Unknown measurement: '+str(name))
                        continue
                    definition = definitions[0]
                    source = definition['source']
                    if source != 'world.kinetic_energy':
                        parts = source.split('.')
                        if len(parts) != 2 or parts[0] not in simulation.world.by_name or parts[1] not in BODY_FIELDS:
                            raise ValueError('Unknown measurement source: '+str(source))
                elif name != 'time' and name in simulation.vars:
                    value = simulation.vars[name]
                    if not isinstance(value, bool) and isinstance(value, float) and (math.isnan(value) or math.isinf(value)):
                        raise ValueError('Measurement must be finite: '+str(name))
            if len(set(names)) != len(names):
                raise ValueError('Duplicate measurement name')
        for trial in self._trials:
            for name, value in trial['parameters'].items():
                simulation._parameter(name, value)
        base = dict(simulation.parameters)
        if simulation.configuration is not None:
            for name, binding in simulation.parameter_bindings.items():
                base[name] = simulation._parameter(name, binding.get())
        self._reset_results()
        self._simulation = simulation
        self._duration = duration
        self._measure_names = names
        self._until = until
        self._evaluate = evaluate
        self._base_parameters = base
        self._base_seed = simulation.seed
        self._state = 'running'
        simulation._experiment = self
        try:
            self._prepare_trial()
        except Exception:
            self._abort()
            raise
        return True

    def _prepare_trial(self):
        simulation = self._simulation
        trial = self.current()
        if trial is None:
            return False
        values = dict(self._base_parameters)
        values.update(trial['parameters'])
        for name, value in values.items():
            simulation.set_parameter(name, value)
        simulation.seed = self._base_seed if trial['seed'] is None else trial['seed']
        simulation._experiment_reset = True
        try:
            simulation.reset()
        finally:
            simulation._experiment_reset = False
        simulation.paused = False
        self._trial_world = simulation.world
        self._trial_start_time = simulation.world.time
        self._trial_active = True
        return True

    def _finish_trial(self):
        simulation = self._simulation
        values = {}
        if self._measure_names is not None or self._evaluate is None:
            measured = simulation.measure()
            if self._measure_names is None:
                supported = set(['time'])
                supported.update(simulation.vars.keys())
                supported.update(simulation.parameters.keys())
                supported.update([item['id'] for item in simulation.spec.get('measurements', [])])
                for name, value in measured.items():
                    if name in supported and (value is None or isinstance(value, (basestring, bool, int, float))):
                        if not isinstance(value, float) or not (math.isnan(value) or math.isinf(value)):
                            values[name] = value
            else:
                for name in self._measure_names:
                    if name in measured:
                        values[name] = measured[name]
                    else:
                        values[name] = simulation.parameters[name]
        if self._evaluate is not None:
            evaluated = self._evaluate(simulation)
            if not isinstance(evaluated, dict):
                raise ValueError('evaluate must return a dictionary')
            for name, value in evaluated.items():
                if not isinstance(value, bool) and isinstance(value, float) and (math.isnan(value) or math.isinf(value)):
                    raise ValueError('Result values must be finite')
                values.update(self._values({name:value}))
        self.record(**values)
        self._trial_active = False
        if self.current() is None:
            self._state = 'finished'
            simulation.paused = True
            simulation.seed = self._base_seed
            simulation._experiment = None
            self._simulation = None
        else:
            self._trial_world = None
            simulation.paused = False

    def pause(self):
        if self._state != 'running' or self._simulation is None:
            return False
        self._state = 'paused'
        self._simulation.paused = True
        return True

    def _abort(self):
        simulation = self._simulation
        if simulation is not None:
            self._state = 'stopped'
            simulation.paused = True
            simulation.seed = self._base_seed
            if simulation._experiment is self:
                simulation._experiment = None
        self._simulation = None
        self._trial_active = False
        self._trial_world = None

    def resume(self):
        if self._state != 'paused' or self._simulation is None:
            return False
        self._state = 'running'
        self._simulation.paused = False
        return True

    def stop(self):
        if not self._active() or self._simulation is None:
            return False
        simulation = self._simulation
        self._state = 'stopped'
        simulation.paused = True
        simulation.seed = self._base_seed
        if simulation._experiment is self:
            simulation._experiment = None
        self._simulation = None
        self._trial_active = False
        self._trial_world = None
        return True

    def running(self):
        return self._state == 'running'

    def paused(self):
        return self._state == 'paused'

    def finished(self):
        return self._state == 'finished'

    def results(self):
        return [{'run':row['run'], 'seed':row['seed'],
                 'parameters':dict(row['parameters']), 'values':dict(row['values'])}
                for row in self._results]

    def _resolve(self, result, name):
        if name == 'run' or name == 'seed':
            return (name in result, result.get(name))
        if name.startswith('parameters.'):
            key = name[len('parameters.'):]
            values = result['parameters']
            return (key in values, values.get(key))
        if name.startswith('values.'):
            key = name[len('values.'):]
            values = result['values']
            return (key in values, values.get(key))
        if name in result['values']:
            return True, result['values'][name]
        if name in result['parameters']:
            return True, result['parameters'][name]
        return False, None

    def series(self, name):
        found = []
        for result in self._results:
            exists, value = self._resolve(result, name)
            if exists:
                found.append(value)
        return found

    def points(self, x_name, y_name):
        found = []
        for result in self._results:
            has_x, x = self._resolve(result, x_name)
            has_y, y = self._resolve(result, y_name)
            if has_x and has_y and not isinstance(x, bool) and isinstance(x, (int, float)) and not isinstance(y, bool) and isinstance(y, (int, float)):
                found.append((x, y))
        return found

    def summary(self, name):
        statistics = Statistics()
        for value in self.series(name):
            if not isinstance(value, bool) and isinstance(value, (int, float)):
                statistics.add(value)
        return statistics.result()

    def reset(self):
        if self._active():
            self.stop()
        del self._results[:]
        self._index = 0
        self._state = 'idle'

    def clear(self):
        if self._active():
            self.stop()
        del self._trials[:]
        del self._results[:]
        self._index = 0
        self._state = 'idle'

    def _reset_results(self):
        del self._results[:]
        self._index = 0

# Machine-readable vocabulary: unknown keys are rejected, not ignored.
CATALOG = {
    'root': ['schemaVersion','title','world','view','parameters','variables','objects','seed','randomSources',
             'forces','controls','actions','events','measurements','tasks','presets','paused'],
    'world': ['gravity','fixed_dt','max_steps','bounds','max_bodies'],
    'view': ['window','scale','origin','background','fps'],
    'parameter': ['default','min','max','step','label','unit'],
    'object': ['id','type','position','velocity','mass','radius','size','vertices','angle','static',
                'restitution','friction','drag','gravity_scale','collision','sensor','color',
                'angular_velocity','fixed_rotation','angular_damping','inertia'],
    'spring': ['type','a','b','stiffness','rest_length','damping'],
    'pairGravity': ['type','G','softening'],
    'constant': ['type','target','force'],
    'control': ['label','action','keys'],
    'action': ['type','target','value','parameter','speed','angle','variable','amount','effect','position','intensity','size','duration','direction','colors','source'],
    'randomSource': ['values','weights'],
    'event': ['on','phase','body','other','min_impulse','min_approach_speed','after','interval','actions'],
    'variable': ['default'],
    'measurement': ['id','source','unit'],
    'preset': ['id','parameters']
}
BODY_FIELDS = ['x','y','vx','vy','ax','ay','mass','speed','kinetic_energy','momentum_x','momentum_y']


def _check(value, kind):
    if not isinstance(value, dict):
        raise ValueError(kind+' must be an object')
    for key in value:
        if key not in CATALOG[kind]:
            raise ValueError('Unknown '+kind+' property: '+str(key))


def _copy(value):
    if isinstance(value, dict):
        return dict([(k,_copy(v)) for k,v in value.items()])
    if isinstance(value, (list,tuple)):
        return [_copy(v) for v in value]
    if value is None or isinstance(value,(basestring,int,float,bool)):
        return value
    raise ValueError('SimSpec requires JSON-compatible values')


def _id(value):
    if not isinstance(value,basestring) or not value or '.' in value or value.startswith('$'):
        raise ValueError('Invalid identifier: '+str(value))
    return value


def _color(value):
    if len(value) != 3:
        raise ValueError('RGB color expected')
    result = []
    for v in value:
        n = ph.number(v)
        if not 0 <= n <= 255 or n != int(n):
            raise ValueError('Invalid RGB color')
        result.append(int(n))
    return tuple(result)


class ParameterBinding(object):
    """Read and update a bounded numeric object attribute or dictionary value."""
    def __init__(self, target, key, minimum, maximum, step=1, precision=None,
                 unit=''):
        if isinstance(target, dict):
            if key not in target:
                raise ValueError('Unknown parameter key: '+str(key))
        elif not hasattr(target, key):
            raise ValueError('Unknown parameter attribute: '+str(key))
        self.target = target
        self.key = key
        self.minimum = ph.number(minimum, 'minimum')
        self.maximum = ph.number(maximum, 'maximum')
        if self.minimum > self.maximum:
            raise ValueError('Parameter minimum must not exceed maximum')
        self.step = ph.positive(step, 'step')
        if precision is not None:
            if isinstance(precision, bool) or not isinstance(precision, int) or precision < 0:
                raise ValueError('precision must be a nonnegative integer')
        self.precision = precision
        self.unit = unit
        self.get()

    def get(self):
        if isinstance(self.target, dict):
            value = self.target[self.key]
        else:
            value = getattr(self.target, self.key)
        return ph.number(value, str(self.key))

    def set(self, value):
        value = ph.number(value, str(self.key))
        if value < self.minimum or value > self.maximum:
            raise ValueError('Parameter out of range: '+str(self.key))
        if self.precision is not None:
            value = round(value, self.precision)
        if isinstance(self.target, dict):
            self.target[self.key] = value
        else:
            setattr(self.target, self.key, value)
        return value

    def change(self, steps=1):
        steps = ph.number(steps, 'steps')
        return self.set(self.get() + steps * self.step)

    def bind_actions(self, increase_action, decrease_action):
        """Connect frameCraft actions to this parameter; call update_actions once per frame."""
        self._increase_action = increase_action
        self._decrease_action = decrease_action
        return self

    def update_actions(self, context=None):
        """Apply newly pressed actions and report whether the value changed."""
        if not hasattr(self, '_increase_action') or not hasattr(self, '_decrease_action'):
            raise ValueError('Parameter actions have not been bound')
        if context is None:
            import frameCraft as context
            context = context._CTX
        if getattr(self, 'locked', False):
            return False
        increase = context.pressed(self._increase_action)
        decrease = context.pressed(self._decrease_action)
        if increase == decrease:
            return False
        old_value = self.get()
        new_value = min(self.maximum, old_value + self.step) if increase else max(self.minimum, old_value - self.step)
        if self.precision is not None:
            new_value = round(new_value, self.precision)
        if new_value == old_value:
            return False
        self.set(new_value)
        return True


class Simulation(object):
    def __init__(self, spec):
        self.spec = _copy(spec)
        _check(self.spec,'root')
        if self.spec.get('schemaVersion') != SCHEMA_VERSION:
            raise ValueError('Expected SimSpec '+SCHEMA_VERSION)
        self.parameter_defs = self.spec.get('parameters',{})
        self.parameters = {}
        self.parameter_bindings = {}
        self.configuration = None
        for name,p in self.parameter_defs.items():
            _id(name)
            _check(p,'parameter')
            lo,hi = ph.number(p['min']),ph.number(p['max'])
            if lo > hi:
                raise ValueError('Invalid parameter range: '+name)
            ph.positive(p.get('step',1),'step')
            self.parameters[name] = self._parameter(name,p['default'])
        self.bindings = []
        self.colors = {}
        self.history = []
        self.history_limit = 600
        self.sample_every = 6
        self._ticks = 0
        self.on_sample = None
        self._measurement_callback = None
        self._measurement_fields = []
        self.vars = {}
        self.effect_handler = None
        self._event_generation = 0
        self._event_busy = False
        self._timer_next = {}
        self.seed=self.spec.get('seed')
        self._experiment = None
        self.random=_random_factory(self.seed)
        self.random_sources=self.spec.get('randomSources',{})
        for name,source in self.random_sources.items():
            _id(name); _check(source,'randomSource')
            values=source.get('values')
            if not isinstance(values,list) or not values:
                raise ValueError('Random source values must be a non-empty list')
            weights=source.get('weights')
            if weights is not None:
                if len(weights)!=len(values) or any(ph.number(w)<0 for w in weights) or sum(weights)<=0:
                    raise ValueError('Invalid random source weights')
        self.statistics={}
        if self.spec.get('variables') is not None:
            for name,definition in self.spec.get('variables',{}).items():
                _id(name); _check(definition,'variable')
        self.reset()
        self._validate_actions()
        self.measure()

    def _parameter(self,name,value):
        p = self.parameter_defs[name]
        v = ph.number(value,name)
        if not p['min'] <= v <= p['max']:
            raise ValueError('Parameter out of range: '+name)
        return v

    def bind_measurements(self, callback, fields):
        self._measurement_fields = _validate_callback_fields(callback, fields)
        self._measurement_callback = callback
        return self

    def unbind_measurements(self):
        self._measurement_callback = None
        self._measurement_fields = []
        return self

    def resolve(self,value):
        if isinstance(value,basestring) and value.startswith('$parameters.'):
            return self.parameters[value[len('$parameters.'):]]
        if isinstance(value,list):
            return [self.resolve(v) for v in value]
        return value

    def _build(self):
        w = self.spec.get('world',{})
        _check(w,'world')
        world = ph.World(**dict([(k,self.resolve(v)) for k,v in w.items()]))
        colors = {}
        for obj in self.spec.get('objects',[]):
            _check(obj,'object')
            name = _id(obj['id'])
            kind = obj['type']
            kw = dict([(k,self.resolve(v)) for k,v in obj.items() if k not in ('id','type','color')])
            if kind == 'circle' and 'size' not in kw and 'vertices' not in kw:
                body = ph.Circle(**kw)
            elif kind == 'box' and 'radius' not in kw and 'vertices' not in kw:
                body = ph.Box(**kw)
            elif kind == 'polygon' and 'vertices' in kw and 'size' not in kw and 'radius' not in kw:
                body = ph.Polygon(**kw)
            else:
                raise ValueError('Invalid object shape: '+str(kind))
            body._initial_angle = body.angle
            body._initial_angular_velocity = body.angular_velocity
            world.add(name,body)
            colors[name] = _color(obj.get('color',[80,180,240]))
        for f in self.spec.get('forces',[]):
            kind = f['type']
            if kind not in ('spring','pairGravity','constant'):
                raise ValueError('Unknown force: '+str(kind))
            _check(f,kind)
            kw = dict([(k,self.resolve(v)) for k,v in f.items() if k != 'type'])
            if kind == 'spring':
                kw['a'] = world.by_name[kw['a']]
                kw['b'] = world.by_name[kw['b']]
                world.add_force(ph.Spring(**kw))
            elif kind == 'pairGravity':
                world.add_force(ph.PairGravity(**kw))
            else:
                body = world.by_name[kw['target']]
                force = ph.vec(kw['force'])
                world.add_force(self._constant(body,force))
        return world,colors

    def _constant(self,body,force):
        def apply(world):
            body.apply_force(force)
        return apply

    def reset(self):
        if self._experiment is not None and not getattr(self, '_experiment_reset', False):
            self._experiment.stop()
        self._event_generation += 1
        if self.configuration is not None:
            for name,binding in self.parameter_bindings.items():
                self.parameters[name] = self._parameter(name,binding.get())
        self.random=_random_factory(self.seed)
        for statistic in self.statistics.values(): statistic.reset()
        self._timer_next = {}
        self.vars = dict([(k,ph.number(v['default'],k)) for k,v in self.spec.get('variables',{}).items()])
        world,colors = self._build()
        for body in world.bodies:
            body._initial_angle = body.angle
            body._initial_angular_velocity = body.angular_velocity
        self.world,self.colors = world,colors
        self.world.reset_events()
        self.paused = bool(self.spec.get('paused',True))
        self.history = []
        self._ticks = 0
        for binding in self.bindings:
            binding.body = self.world.by_name[binding.body.name]
            binding.sync()
        self._sample()

    def collision_events(self):
        """Return collision lifecycle events queued by the latest world update."""
        return self.world.events

    def sensor_events(self):
        """Return sensor overlap lifecycle events queued by the latest update."""
        return self.world.sensor_events

    def raycast(self, origin, direction, max_distance, exclude=None, include_sensors=False):
        return self.world.raycast(origin, direction, max_distance, exclude, include_sensors)

    def set_parameter(self,name,value):
        """Parameters are staged; reset or launch applies model bindings."""
        value = self._parameter(name,value)
        self.parameters[name] = value
        if self.configuration is not None:
            self.parameter_bindings[name].set(value)

    def bind_configuration(self, configuration):
        """Bind named SimSpec parameters to a DataLab-style configuration mapping.

        Configuration entries are bounded ParameterBinding instances. The mapping is
        authoritative on reset; parameter values are then applied by the normal reset
        rebuild, which also refreshes body references.
        """
        if not isinstance(configuration, dict):
            raise ValueError('Configuration must be a mapping')
        if len(self.bindings):
            raise ValueError('Configuration must be bound before installation')
        bindings = {}
        for name,definition in self.parameter_defs.items():
            if name not in configuration:
                raise ValueError('Missing configured parameter: '+name)
            binding = configuration[name]
            if not isinstance(binding, ParameterBinding):
                raise ValueError('Configured parameter must use ParameterBinding: '+name)
            if binding.minimum != ph.number(definition['min']) or binding.maximum != ph.number(definition['max']):
                raise ValueError('Configured parameter bounds do not match SimSpec: '+name)
            bindings[name] = binding
        self.configuration = configuration
        self.parameter_bindings = bindings
        for name,binding in bindings.items():
            value = self._parameter(name,binding.get())
            self.parameters[name] = value
            binding.set(value)
        simulation._experiment_reset = True
        try:
            simulation.reset()
        finally:
            simulation._experiment_reset = False
        return self

    def random_float(self, low=0.0, high=1.0):
        return low+(high-low)*self.random.random()

    def random_int(self, low, high):
        return self.random.randint(low,high)

    def choose(self, values, weights=None):
        if not values: raise ValueError('Cannot choose from an empty list')
        if weights is None: return self.random.choice(values)
        if len(values)!=len(weights) or any(ph.number(w)<0 for w in weights) or sum(weights)<=0:
            raise ValueError('Invalid weights')
        point=self.random.random()*sum(weights); total=0
        for value,weight in zip(values,weights):
            total+=weight
            if point<total: return value
        return values[-1]

    def observe(self, name, value):
        if name not in self.statistics: self.statistics[name]=Statistics()
        return self.statistics[name].add(value)

    def count_result(self, name, value):
        if name not in self.statistics: self.statistics[name]=Statistics()
        self.statistics[name].count_value(value)

    def statistic(self, name):
        return self.statistics[name].result()

    def preset(self,name):
        for p in self.spec.get('presets',[]):
            if p['id'] == name:
                values = dict(self.parameters)
                for key,val in p['parameters'].items():
                    values[key] = self._parameter(key,val)
                old = self.parameters
                self.parameters = values
                try:
                    self.reset()
                except Exception:
                    self.parameters = old
                    raise
                return
        raise ValueError('Unknown preset: '+name)

    def _validate_actions(self):
        actions = self.spec.get('actions',{})
        allowed = ['reset','pause','resume','toggle','step','setVelocity','setPolarVelocity','impulse','increase','decrease','setVariable','addVariable','effect','sampleRandom']
        for name,seq in actions.items():
            _id(name)
            if not isinstance(seq,list) or len(seq)>32:
                raise ValueError('Action must be a list of at most 32 operations')
            for a in seq:
                _check(a,'action')
                kind = a['type']
                if kind not in allowed:
                    raise ValueError('Unknown action: '+kind)
                if kind in ('setVelocity','setPolarVelocity','impulse'):
                    self.world.by_name[a['target']]
                    if kind == 'setPolarVelocity':
                        ph.nonnegative(self.resolve(a['speed']),'speed')
                        ph.number(self.resolve(a['angle']))
                    else:
                        ph.vec(self.resolve(a['value']))
                if kind in ('increase','decrease'):
                    self.parameter_defs[a['parameter']]
                if kind in ('setVariable','addVariable'):
                    if a['variable'] not in self.vars: raise ValueError('Unknown simulation variable')
                    ph.number(a.get('value',a.get('amount')))
                if kind == 'sampleRandom':
                    if a.get('source') not in self.random_sources: raise ValueError('Unknown random source')
                    if a.get('variable') not in self.vars: raise ValueError('Unknown simulation variable')
                if kind == 'effect':
                    if a['effect'] not in ('explosion','fire','smoke','sparks','electric','dust','debris','shockwave','confetti'):
                        raise ValueError('Unknown effect profile: '+str(a['effect']))
        for c in self.spec.get('controls',[]):
            _check(c,'control')
            if c['action'] not in actions:
                raise ValueError('Unknown control action: '+c['action'])
        seen = []
        for m in self.spec.get('measurements',[]):
            _check(m,'measurement')
            name = _id(m['id'])
            if name == 'time' or name in seen:
                raise ValueError('Duplicate measurement: '+name)
            seen.append(name)
        for p in self.spec.get('presets',[]):
            _check(p,'preset')
            _id(p['id'])
            for key,val in p['parameters'].items():
                self._parameter(key,val)
        for rule in self.spec.get('events',[]):
            _check(rule,'event')
            if rule.get('on') not in ('collision','sensor','timer'): raise ValueError('Unknown event type')
            if rule['on']=='timer':
                ph.nonnegative(rule['after'],'after')
                if 'interval' in rule: ph.positive(rule['interval'],'interval')
            else:
                if rule.get('phase','begin') not in ('begin','stay','end'): raise ValueError('Invalid event phase')
                for key in ('body','other'):
                    if key in rule and rule[key]!='auto': self.world.by_name[rule[key]]
                for key in ('min_impulse','min_approach_speed'):
                    if key in rule: ph.nonnegative(rule[key],key)
            if len(rule.get('actions',[]))>32: raise ValueError('Too many event actions')
            for operation in rule.get('actions',[]):
                _check(operation,'action')
                if operation.get('type') not in allowed: raise ValueError('Unknown event action')

    def action(self,name):
        self._run_actions(self.spec.get('actions',{})[name],None)

    def set_effect_handler(self, handler):
        """Set optional callable(name, pixel_position, **options); None disables visuals."""
        self.effect_handler=handler

    def _run_actions(self, actions, event):
        generation=self._event_generation
        for a in actions[:32]:
            if generation != self._event_generation: break
            k = a['type']
            if k == 'reset': self.reset()
            elif k == 'pause': self.paused = True
            elif k == 'resume': self.paused = False
            elif k == 'toggle': self.paused = not self.paused
            elif k == 'step': self.single_step()
            elif k in ('increase','decrease'):
                p = a['parameter']
                d = self.parameter_defs[p]
                step = d.get('step',1)*(1 if k == 'increase' else -1)
                self.set_parameter(p,max(d['min'],min(d['max'],self.parameters[p]+step)))
            elif k in ('setVariable','addVariable'):
                key=a['variable']; value=ph.number(a.get('value',a.get('amount')))
                self.vars[key]=value if k=='setVariable' else self.vars[key]+value
            elif k=='sampleRandom':
                source=self.random_sources[a['source']]
                values=source['values']; weights=source.get('weights')
                self.vars[a['variable']]=self.choose(values,weights)
            elif k=='effect':
                if self.effect_handler is None:
                    continue
                pos=a.get('position',[0,0])
                if pos=='contact' and event and 'contact' in event: pos=event['contact'].point
                elif isinstance(pos,basestring) and pos in self.world.by_name:
                    b=self.world.by_name[pos]; pos=(b.x,b.y)
                view=self.spec.get('view',{}); scale=ph.positive(view.get('scale',20),'scale'); origin=ph.vec(view.get('origin',[20,500]))
                pixel=(origin[0]+pos[0]*scale,origin[1]-pos[1]*scale)
                self.effect_handler(a['effect'],pixel,intensity=a.get('intensity',1),size=a.get('size',1),duration=a.get('duration',1),direction=a.get('direction',0),colors=a.get('colors'))
            else:
                b = self.world.by_name[a['target']]
                if k == 'setVelocity': b.set_velocity(self.resolve(a['value']))
                elif k == 'impulse': b.apply_impulse(self.resolve(a['value']))
                elif k == 'setPolarVelocity':
                    v = ph.nonnegative(self.resolve(a['speed']),'speed')
                    angle = ph.number(self.resolve(a['angle']))*math.pi/180
                    b.set_velocity((v*math.cos(angle),v*math.sin(angle)))

    def measure(self):
        result = {'time':self.world.time}
        result.update(self.vars)
        for m in self.spec.get('measurements',[]):
            src = m['source']
            if src == 'world.kinetic_energy':
                val = self.world.kinetic_energy()
            else:
                parts = src.split('.')
                if len(parts) != 2 or parts[1] not in BODY_FIELDS:
                    raise ValueError('Unknown measurement source: '+src)
                b = self.world.by_name[parts[0]]
                key = parts[1]
                if key == 'speed': val = b.speed()
                elif key == 'kinetic_energy': val = b.kinetic_energy()
                elif key == 'momentum_x': val = b.momentum()[0]
                elif key == 'momentum_y': val = b.momentum()[1]
                else: val = getattr(b,key)
            result[m['id']] = val
        return result

    def configure_history(self, limit=None, every=None):
        new_limit = self.history_limit
        new_every = self.sample_every
        if limit is not None:
            if isinstance(limit, bool) or not isinstance(limit, int) or limit <= 0:
                raise ValueError('limit must be a positive integer')
            new_limit = limit
        if every is not None:
            if isinstance(every, bool) or not isinstance(every, int) or every <= 0:
                raise ValueError('every must be a positive integer')
            new_every = every
        self.history_limit = new_limit
        self.sample_every = new_every
        if len(self.history) > new_limit:
            del self.history[:-new_limit]
        return self

    def latest(self, name, default=None):
        for row in reversed(self.history):
            if name in row:
                return row[name]
        return default

    def series(self, name, limit=None):
        if limit is not None:
            if isinstance(limit, bool) or not isinstance(limit, int) or limit < 0:
                raise ValueError('limit must be a nonnegative integer')
            if limit == 0:
                return []
        values = [row[name] for row in self.history if name in row]
        return values if limit is None else values[-limit:]

    def points(self, x_name, y_name, limit=None):
        if limit is not None:
            if isinstance(limit, bool) or not isinstance(limit, int) or limit < 0:
                raise ValueError('limit must be a nonnegative integer')
            if limit == 0:
                return []
        values = [(row[x_name], row[y_name]) for row in self.history
                  if x_name in row and y_name in row]
        return values if limit is None else values[-limit:]

    def summary(self, name, limit=None):
        statistics = Statistics()
        for value in self.series(name, limit):
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                continue
            statistics.add(value)
        return statistics.result()

    def clear_history(self):
        del self.history[:]

    def _sample(self):
        row = self.measure()
        self.history.append(row)
        if len(self.history)>self.history_limit:
            self.history.pop(0)
        if self.on_sample is not None:
            self.on_sample(dict(row))
        if self._measurement_callback is not None:
            _transfer_numeric(self._measurement_callback, self._measurement_fields,
                              lambda name: (name in row, row.get(name)))
        self._initial_measurements_pending = False

    def _after_tick(self,world):
        if not self._event_busy:
            self._event_busy=True
            try:
                generation=self._event_generation; count=0
                for i,rule in enumerate(self.spec.get('events',[])):
                    matches=[]
                    if rule['on']=='timer':
                        due=self._timer_next.get(i,rule['after'])
                        if world.time+1e-12>=due:
                            matches=[{'type':'timer'}]
                            if 'interval' in rule: self._timer_next[i]=world.time+rule['interval']
                            else: self._timer_next[i]=float('inf')
                    else:
                        source=world.events if rule['on']=='collision' else world.sensor_events
                        for ev in source:
                            if ev['type']!=rule.get('phase','begin'): continue
                            info=ev.get('contact',ev.get('sensor')); names=(info.body_a.name,info.body_b.name)
                            required=[rule.get('body'),rule.get('other')]; required=[x for x in required if x not in (None,'auto')]
                            if not all(x in names for x in required): continue
                            if rule['on']=='collision' and (info.normal_impulse<rule.get('min_impulse',0) or info.approach_speed<rule.get('min_approach_speed',0)): continue
                            matches.append(ev)
                    for ev in matches:
                        if count>=64 or generation!=self._event_generation: break
                        count+=1; self._run_actions(rule.get('actions',[]),ev)
                    if generation!=self._event_generation: break
            finally: self._event_busy=False
        self._ticks += 1
        if self._ticks % self.sample_every == 0:
            self._sample()

    def update(self,dt):
        experiment = self._experiment
        if experiment is not None and experiment._state == 'running':
            if experiment._trial_active and self.world is not experiment._trial_world:
                experiment.stop()
                self.sync()
                return
            if not experiment._trial_active:
                try:
                    experiment._prepare_trial()
                except Exception:
                    experiment._abort()
                    raise
                if experiment._state != 'running':
                    return
            if not self.paused:
                world = self.world
                world = self.world
                remaining = experiment._duration - (world.time - experiment._trial_start_time)
                steps = max(1, int(math.ceil(max(0.0, remaining - 1e-12) / world.fixed_dt)))
                allowed = max(0.0, steps * world.fixed_dt - world.accumulator)
                step_dt = min(dt, allowed) if allowed > 0 else 0.0
                generation = self._event_generation
                trial_world = experiment._trial_world
                try:
                    if trial_world is not world:
                        experiment._abort()
                        return
                    world.step(step_dt,self._after_tick)
                    self.sync()
                    if self.world is not world or self.world is not trial_world or self._event_generation != generation:
                        experiment._abort()
                        return
                    if not experiment._trial_active:
                        return
                    elapsed = world.time - experiment._trial_start_time
                    done = elapsed + 1e-10 >= experiment._duration
                    if experiment._until is not None and experiment._until(self):
                        done = True
                    if done:
                        experiment._finish_trial()
                except Exception:
                    experiment._abort()
                    raise
                return
            self.sync()
            return
        if not self.paused:
            self.world.step(dt,self._after_tick)
        self.sync()

    def single_step(self):
        self.paused = True
        self.world.tick()
        self._after_tick(self.world)
        self.sync()

    def sync(self):
        for binding in self.bindings:
            binding.sync()

    def install(self, scene='simulation'):
        """Configure Core; call fc.START locally or let CodeRoom boot the scene."""
        import frameCraft as fc
        import frameCraftGFX as gfx
        import frameCraftUI as ui
        view = self.spec.get('view',{})
        _check(view,'view')
        window = view.get('window',[800,600])
        width,height = int(window[0]),int(window[1])
        if not (320<=width<=1920 and 240<=height<=1080):
            raise ValueError('Unsupported window size')
        scale = ph.positive(view.get('scale',20),'scale')
        origin = ph.vec(view.get('origin',[20,height-100]))
        controls = self.spec.get('controls',[])
        if len(controls)>12:
            raise ValueError('At most 12 controls')
        fc.GAME(self.spec.get('title','Simulation'),window=(width,height),
                fps=int(view.get('fps',60)),background=_color(view.get('background',[18,24,36])))
        fc.SCENE(scene)
        sim = self
        sim.set_effect_handler(lambda name,position,**options: gfx.effect(name,position,**options))

        @fc.SCENE_BUILD(scene)
        def build(ctx):
            sim.bindings = []
            sim.reset()
            for b in sim.world.bodies:
                e = fc.ENTITY('sim_'+b.name,tag='sim_body')
                w,h = max(1,int(b.width*scale)),max(1,int(b.height*scale))
                fc.RECT(e.name,w,h)
                color = sim.colors[b.name]
                if b.shape == 'circle':
                    part = gfx.P_CIRCLE(0,0,max(1,int(b.radius*scale)),fill=color)
                elif b.shape == 'polygon':
                    pts=ph.world_vertices(b)
                    local=[((p[0]-b.x)*scale,-(p[1]-b.y)*scale) for p in pts]
                    part=gfx.P_POLY(local,fill=color)
                elif b.angle != 0 or not b.fixed_rotation:
                    local=[((p[0]-b.x)*scale,-(p[1]-b.y)*scale) for p in ph.world_vertices(b)]
                    part=gfx.P_POLY(local,fill=color)
                else:
                    part = gfx.P_RECT(-w/2.0,-h/2.0,w,h,fill=color)
                gfx.set_gfx(e,[part])
                sim.bindings.append(ph.EntityBinding(b,e,scale,origin))
            cols = max(1,width//130)
            for i,c in enumerate(controls):
                key = 'sim_control_'+str(i)
                fc.BIND(key,c.get('keys',[]))
                fc.VBUTTON(key,key,(8+(i%cols)*130,height-36*((len(controls)+cols-1)//cols)+36*(i//cols),124,32),c['label'])
            ui.UI_TEXT('sim_status',8,8,bind='sim_status',size=18)
            ui.UI_TEXT('sim_parameters',8,28,bind='sim_parameters',size=16)
            ui.UI_TEXT('sim_measurements',8,46,bind='sim_measurements',size=16)

            def update(ctx):
                for i,c in enumerate(controls):
                    if ctx.pressed('sim_control_'+str(i)):
                        sim.action(c['action'])
                sim.update(ctx.dt)
                for binding in sim.bindings:
                    binding.sync()
                    b=binding.body
                    if b.shape in ('box','polygon'):
                        pts=ph.world_vertices(b)
                        local=[((p[0]-b.x)*scale,-(p[1]-b.y)*scale) for p in pts]
                        gfx.set_gfx(binding.entity,[gfx.P_POLY(local,fill=sim.colors[b.name])])
                ctx.vars['sim_status'] = ('Pause' if sim.paused else 'Run')+' | t=%.2f s'%sim.world.time
                ctx.vars['sim_parameters'] = ' | '.join([str(k)+'=%.2f'%sim.parameters[k] for k in sim.parameters])
                values = sim.measure()
                ctx.vars['sim_measurements'] = ' | '.join([m['id']+'=%.2f'%values[m['id']] for m in sim.spec.get('measurements',[])])
                ctx.vars['sim_values'] = values
            fc.RULE(update)
        return self


def validate(spec):
    """Validate supported structure and initial model; raises on invalid input."""
    Simulation(spec)
    return True


def load_json(text):
    """Optional convenience; requires json support in the host."""
    import json
    return Simulation(json.loads(text))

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
        self.vars = {}
        self.effect_handler = None
        self._event_generation = 0
        self._event_busy = False
        self._timer_next = {}
        self.seed=self.spec.get('seed')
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
        self.reset()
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

    def _sample(self):
        row = self.measure()
        self.history.append(row)
        if len(self.history)>self.history_limit:
            self.history.pop(0)
        if self.on_sample is not None:
            self.on_sample(dict(row))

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

# frameCraftSim - Simulation Framework / SimSpec 0.1
# Build. Simulate. Explore.
"""Declarative simulation runtime; uses only public frameCraft hooks.
Pass JSON-compatible dictionaries; JSON parsing is optional on the host.
"""
import math
import frameCraftPhysics as ph

try:
    basestring
except NameError:
    basestring = str

SCHEMA_VERSION = '0.1'

# Machine-readable vocabulary: unknown keys are rejected, not ignored.
CATALOG = {
    'root': ['schemaVersion','title','world','view','parameters','objects',
             'forces','controls','actions','measurements','tasks','presets','paused'],
    'world': ['gravity','fixed_dt','max_steps','bounds','max_bodies'],
    'view': ['window','scale','origin','background','fps'],
    'parameter': ['default','min','max','step','label','unit'],
    'object': ['id','type','position','velocity','mass','radius','size','static',
               'restitution','friction','drag','gravity_scale','collision','color'],
    'spring': ['type','a','b','stiffness','rest_length','damping'],
    'pairGravity': ['type','G','softening'],
    'constant': ['type','target','force'],
    'control': ['label','action','keys'],
    'action': ['type','target','value','parameter','speed','angle'],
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


class Simulation(object):
    def __init__(self, spec):
        self.spec = _copy(spec)
        _check(self.spec,'root')
        if self.spec.get('schemaVersion') != SCHEMA_VERSION:
            raise ValueError('Expected SimSpec '+SCHEMA_VERSION)
        self.parameter_defs = self.spec.get('parameters',{})
        self.parameters = {}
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
            if kind == 'circle' and 'size' not in kw:
                body = ph.Circle(**kw)
            elif kind == 'box' and 'radius' not in kw:
                body = ph.Box(**kw)
            else:
                raise ValueError('Invalid object shape: '+str(kind))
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
        world,colors = self._build()
        self.world,self.colors = world,colors
        self.paused = bool(self.spec.get('paused',True))
        self.history = []
        self._ticks = 0
        for binding in self.bindings:
            binding.body = self.world.by_name[binding.body.name]
            binding.sync()
        self._sample()

    def set_parameter(self,name,value):
        """Parameters are staged; reset or launch applies model bindings."""
        self.parameters[name] = self._parameter(name,value)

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
        allowed = ['reset','pause','resume','toggle','step','setVelocity','setPolarVelocity','impulse','increase','decrease']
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

    def action(self,name):
        for a in self.spec.get('actions',{})[name]:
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

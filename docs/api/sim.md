# Simulation API (`frameCraftSim`)

`frameCraftSim` implements SimSpec 0.1, simulation orchestration, bounded history/statistics, adjustable parameter bindings and experiment trials. The model layer uses `frameCraftPhysics`; it can run headlessly without Pygame. `Simulation.install()` imports Core/GFX/UI and therefore needs a compatible renderer.

## Contents

- [SimSpec validation](#simspec-validation)
- [Simulation lifecycle](#simulation-lifecycle)
- [Parameters and bindings](#parameters-and-bindings)
- [Actions, events and random values](#actions-events-and-random-values)
- [Measurements and history](#measurements-and-history)
- [Statistics](#statistics)
- [ExperimentSeries](#experimentseries)
- [Optional configuration integration](#optional-configuration-integration)
- [Core installation and charts](#core-installation-and-charts)

## SimSpec validation

```python
SCHEMA_VERSION = '0.1'
Simulation(spec)
validate(spec)       # True or raises
load_json(text)      # Simulation; requires host json module
```

Input must be JSON-compatible dictionaries/lists/scalars; constructor copies data. Unknown keys are rejected. Required root fields: `schemaVersion` equal to `"0.1"`, and `objects` list. Identifiers are nonempty strings, cannot contain `.`, and cannot start with `$`.

| Object | Allowed keys |
|---|---|
| root | `schemaVersion,title,world,view,parameters,variables,objects,seed,randomSources,forces,controls,actions,events,measurements,tasks,presets,paused` |
| world | `gravity,fixed_dt,max_steps,bounds,max_bodies` |
| view | `window,scale,origin,background,fps` |
| parameter | `default,min,max,step,label,unit` |
| variable | `default` |
| object | `id,type,position,velocity,mass,radius,size,vertices,angle,static,restitution,friction,drag,gravity_scale,collision,sensor,color,angular_velocity,fixed_rotation,angular_damping,inertia` |
| spring | `type,a,b,stiffness,rest_length,damping` |
| pairGravity | `type,G,softening` |
| constant | `type,target,force` |
| control | `label,action,keys` |
| randomSource | `values,weights` |
| action operation | `type,target,value,parameter,speed,angle,variable,amount,effect,position,intensity,size,duration,direction,colors,source` |
| event | `on,phase,body,other,min_impulse,min_approach_speed,after,interval,actions` |
| measurement | `id,source,unit` |
| preset | `id,parameters` |

`tasks` is accepted but has no runtime behavior. Object `type`: `circle`, `box`, `polygon`; geometry combinations follow Physics constructors. Forces: `spring`, `pairGravity`, `constant`. Action types: `reset`, `pause`, `resume`, `toggle`, `step`, `setVelocity`, `setPolarVelocity`, `impulse`, `increase`, `decrease`, `setVariable`, `addVariable`, `effect`, `sampleRandom`. Action lists and event action lists are limited to 32. Events use `collision`, `sensor`, `timer`; phase is `begin`, `stay`, `end`. Parameter values are numeric within bounds; variable defaults numeric. Random source values are nonempty; weights, if present, must match, be nonnegative and have positive sum.

Measurement `source` is exactly `world.kinetic_energy` or `BODY_ID.FIELD`; `FIELD` is `x,y,vx,vy,ax,ay,mass,speed,kinetic_energy,momentum_x,momentum_y`. Do not use `type`, `body`, `axis`, `point`, `direction` or `max_distance` on measurement objects.

## Simulation lifecycle

| API | Signature | Return / behavior |
|---|---|---|
| `Simulation` | `Simulation(spec)` | Validates/builds initial Physics world and initializes model state. |
| `reset` | `reset(self)` | No explicit return. Rebuilds world; resets RNG to seed, variables, statistic objects, timers, event state and history; restores configured pause state. Refreshes binding body references and records one initial history sample immediately. |
| `update` | `update(self,dt)` | No explicit return. If unpaused, advances `world.step(dt,self._after_tick)` and syncs bindings. If paused, syncs only. During experiment, advances active trial, evaluates duration/`until` and prepares/completes trials. |
| `single_step` | `single_step(self)` | Sets paused true, advances exactly one `world.tick()`, processes post-tick events/sampling and syncs. |
| `sync` | `sync(self)` | Synchronizes all `EntityBinding`s. |
| `collision_events` | `collision_events(self)` | Current `world.events` list. |
| `sensor_events` | `sensor_events(self)` | Current `world.sensor_events` list. |
| `raycast` | `raycast(self,origin,direction,max_distance,exclude=None,include_sensors=False)` | Pass-through to Physics World; exclude is one body. |
| `action` | `action(self,name)` | Executes declared action list; unknown name raises through lookup. |
| `set_effect_handler` | `set_effect_handler(self,handler)` | Sets optional `(name,pixel_position,**options)` callback; `None` disables visual effects. |
| `preset` | `preset(self,name)` | Applies preset parameters and resets; unknown preset raises `ValueError`. |

Model state includes `spec`, `world`, `parameters`, `parameter_defs`, `vars`, `statistics`, `history`, `paused`, `seed`, `random`, `bindings`, `colors`, and optional callbacks. `variables` is not a public state attribute; Sim variables are exposed as `vars`.

## Parameters and bindings

`set_parameter(name,value)` validates and stages bounded numeric value. If configuration is bound, the corresponding binding is also set. A reset/rebuild reapplies model parameters.

```text
ParameterBinding(target,key,minimum,maximum,step=1,precision=None,unit='')
```

Target is a dict containing `key` or an object with that attribute. Minimum/maximum numeric and ordered; `step` positive; precision optional nonnegative integer.

| Method | Signature | Return / behavior |
|---|---|---|
| `get` | `get(self)` | Current numeric value. |
| `set` | `set(self,value)` | Sets in bounds, optional rounding; returns assigned value. |
| `change` | `change(self,steps=1)` | Sets `current + steps*step`; returns value. |
| `bind_actions` | `bind_actions(self,increase_action,decrease_action)` | Stores Core action names; returns self. |
| `update_actions` | `update_actions(self,context=None)` | Uses `context.pressed`; returns whether value changed. If no context, uses Core context. Both/neither action edges yield false. |

`Simulation.bind_configuration(configuration)` validates a dict mapping every SimSpec parameter to a `ParameterBinding` with exactly matching bounds; call before installation (`bindings` must be empty). It copies each binding value into the model, normalizes the binding to the accepted parameter value, and rebuilds the simulation. It returns `self`. On later `reset()`, the configured binding values are reapplied.

```python
spec = {
    'schemaVersion': '0.1',
    'world': {'gravity': [0, '$parameters.gravity_y'], 'fixed_dt': 0.1,
              'max_steps': 4},
    'objects': [{'id': 'ball', 'type': 'circle', 'radius': 0.1,
                 'position': [0, 1], 'velocity': [0, 0]}],
    'parameters': {'gravity_y': {'default': -10, 'min': -20, 'max': 0}},
}
settings = {'gravity_y': -8}
binding = ParameterBinding(settings, 'gravity_y', -20, 0)
simulation = Simulation(spec)
simulation.bind_configuration({'gravity_y': binding})
assert simulation.parameters['gravity_y'] == -8
binding.set(-6)
simulation.reset()
assert simulation.parameters['gravity_y'] == -6
assert simulation.world.gravity[1] == -6
```

## Actions, events and random values

Actions use closed operation vocabulary above. `increase`/`decrease` change by the parameter's configured `step`; supplied `amount` is not used for these operations. `setVelocity`/`impulse` take a two-vector in `value`; `setPolarVelocity` uses nonnegative speed and degree angle. Variable actions require declared variable. `effect` uses a built-in GFX profile and optional effect handler; with no handler, visual operation has no effect.

Events: collision/sensor records have phases `begin`, `stay`, `end`; optional `body`/`other` are existing body IDs or `"auto"`. Physical collision thresholds `min_impulse` and `min_approach_speed` are nonnegative. Timer event requires nonnegative `after`, optional positive `interval`. Runtime bounds event actions per tick to 64 dispatched matches.

| Method | Signature | Return |
|---|---|---|
| `resolve` | `resolve(self,value)` | Resolves `$parameters.NAME` and nested lists. |
| `random_float` | `random_float(self,low=0.0,high=1.0)` | Seeded float in interval interpolation. |
| `random_int` | `random_int(self,low,high)` | Inclusive integer. |
| `choose` | `choose(self,values,weights=None)` | Chosen value; optional nonnegative weights with positive sum. |

Each Simulation owns RNG. Reset returns to configured seed; same sequence of calls is repeatable within the chosen RNG implementation, but fallback RNG implementations can differ.

## Measurements and history

`measure()` returns a dictionary with `time`, current simulation variables, parameters and configured measurement IDs. Configured body fields derive from the current Physics body; `world.kinetic_energy` derives from the world. `unit` is descriptive metadata.

| API | Signature | Return / behavior |
|---|---|---|
| `bind_measurements` | `bind_measurements(self,callback,fields)` | Callback `(output_name,value)` for available numeric fields; returns self. Fields list/tuple maps same-name, dict maps source to output name. |
| `unbind_measurements` | `unbind_measurements(self)` | Clears measurement callback binding. |
| `configure_history` | `configure_history(self,limit=None,every=None)` | Sets positive integer history limit and/or sample interval in ticks; returns self. |
| `latest` | `latest(self,name,default=None)` | Most recent field value or default. |
| `series` | `series(self,name,limit=None)` | Values from stored samples; optional nonnegative integer tail limit. |
| `points` | `points(self,x_name,y_name,limit=None)` | Pairs from rows containing both fields; optional tail limit. |
| `summary` | `summary(self,name,limit=None)` | `Statistics.result()` over numeric values. |
| `clear_history` | `clear_history(self)` | Clears stored rows. |

Default history limit is 600, sample every 6 ticks. `reset()` clears history and immediately records one initial sample; later samples are appended on ticks according to `sample_every`. Bound callback runs on each sample.

## Statistics

`Statistics()` methods: `reset(self)`, `add(self,value)->self`, `count_value(self,value)`, `result(self)`, `histogram(self,edges)`. Numeric `add` uses finite numeric input and Welford population variance. `count_value` only updates frequencies. `result()` keys: `count,sum,min,max,mean,variance,standard_deviation,frequencies,relative_frequencies`. With no numeric observations, count/sum are zero, min/max/mean/variance/deviation are `None`; frequencies can still contain categorical counts. Histogram edges strictly increase; bins are left-inclusive/right-exclusive except final right edge included; values outside edges omitted.

Simulation convenience: `observe(name,value)` returns Statistics.add result; `count_result(name,value)` counts; `statistic(name)` returns result or raises `KeyError` if absent.

## ExperimentSeries

`ExperimentSeries(limit=1000)` stores bounded trial definitions and result snapshots.

| Method | Signature | Return / behavior |
|---|---|---|
| `bind_results` | `bind_results(self,callback,fields)` | Callback `(output_name,value)`; returns self. |
| `unbind_results` | `unbind_results(self)` | Clears binding; returns self. |
| `add` | `add(self,**parameters)` | Adds one run; returns self. |
| `sweep` | `sweep(self,name,start,stop,step,**parameters)` | Adds inclusive-direction numeric sweep; invalid/zero direction or capacity overflow raises. Returns self. |
| `repeat` | `repeat(self,count,seed=None,**parameters)` | Adds positive count; optional seeds increment by run; returns self. |
| `count` / `completed` | `count(self)`, `completed(self)` | Planned / result counts. |
| `progress` | `progress(self)` | Completed/planned float; zero for no trials. |
| `current` | `current(self)` | Copy of current trial or `None`. |
| `record` | `record(self,**values)` | Stores current trial result; bool. |
| `run` | `run(self,simulation,duration,measure=None,until=None,evaluate=None)` | Starts automatic run; bool. Duration finite positive seconds; measure list/tuple of supported names; `until(simulation)` truthy ends early; `evaluate(simulation)` must return dict. |
| `pause` / `resume` / `stop` | `pause(self)`, `resume(self)`, `stop(self)` | Bool; update experiment and simulation paused state. |
| `running` / `paused` / `finished` | `running(self)`, `paused(self)`, `finished(self)` | Bool status queries. |
| `results` | `results(self)` | Independent copies of result rows. |
| `series` | `series(self,name)` | Values resolved by result field path. |
| `points` | `points(self,x_name,y_name)` | Numeric non-bool coordinate pairs. |
| `summary` | `summary(self,name)` | Statistics over numeric series values. |
| `reset` | `reset(self)` | Stops if active, clears results/index, keeps trials. |
| `clear` | `clear(self)` | Stops if active; clears trials/results/index. |

Trials are not edited while running or after finished. `run` resets results and prepares the first trial; Simulation updates advance trials automatically. A trial ends at requested elapsed simulation seconds or when `until` returns truthy. At finish the simulation is paused and its original seed restored. `evaluate` may add result fields; it must return a dict with supported scalar values. `measure` selects known measurement names; it does not calculate new derived measurements.

## Optional configuration integration

No DataLab module is imported or required here. `bind_configuration` is a generic mapping point; callers may adapt an external configuration source to `ParameterBinding`. Do not assume a DataLab package, API or host service.

## Core installation and charts

`install(self,scene='simulation')` configures Core with `GAME`, registers a scene and a `RULE`, creates Core entities and `EntityBinding`s, draws body GFX, binds declared controls to VBUTTONs and writes status/parameter/measurement strings to UI. Window dimensions must be within the implementation's accepted bounds (width 320–1920, height 240–1080); controls at most 12. It returns self. Local CPython may call `fc.START()`; a host must boot/call hooks itself. Do not separately call `update()` if using the installed rule.

For richer charts, read values via `measure()`, `series()` or `points()` and pass points to `frameCraftUI.LineChart`; charts are display only and do not alter model state. Explicitly label units and distinguish sampled history from current measurements.
# Agent API (`frameCraftAgent`)

`AgentEnvironment` wraps a `frameCraftSim.Simulation` and exposes only explicitly selected actions, scalar observations and measurements. It is an optional adapter; normal projects do not need to import it. The model remains responsible for its own rules and valid state changes.

## AgentEnvironment

```python
AgentEnvironment(simulation, actions, observations=None, metrics=None)
```

`simulation` must provide callable `reset`, `action`, `single_step`, and `measure`, plus `seed`, `parameters`, and a SimSpec `spec`. `actions` is a list/tuple of declared action names; actions containing a `step` operation are rejected because the adapter owns tick advancement. `observations` and `metrics` are lists/tuples of names returned by `simulation.measure()`; selected values must be scalar. Invalid/unlisted names raise `ValueError`. The underlying `simulation` remains available as `.simulation` for setup, but callers should not mutate it during an agent run. Adapter mutations are rejected while its ExperimentSeries is running or paused. `frameCraftAgent` does not provide generic transactional protection against direct external mutation of `.simulation`.

| Method | Signature | Return / important behavior |
|---|---|---|
| `reset` | `reset(seed=None)` | Resets the wrapped simulation, forces pause, clears run/trace state, returns selected observations. `None` reuses the saved seed. |
| `observe` | `observe()` | New dict of selected observations. |
| `action` | `action(name, reason=None)` | Applies one allowed declared action and returns `True`; no tick is advanced. Optional `reason` is recorded if tracing. |
| `step` | `step(action, ticks=1, reason=None)` | Applies the action once, advances a positive integer number of `Simulation.single_step()` ticks (unless completion occurs), returns observations. Remains paused and syncs once at the end. |
| `advance` | `advance(ticks, until=None)` | Advances bounded positive integer ticks without action; optional `until(observations)` stops the block early. Returns observations. |
| `measure` | `measure()` | New dict of selected metric values. |
| `run_info` | `run_info()` | Dict with `seed`, executed agent `ticks`, and copied starting `parameters`. |
| `configure_evaluation` | `configure_evaluation(goal=None, failure=None, evaluate=None, max_ticks=None)` | Callbacks receive `(observations, metrics)`. `goal`/`failure` return truthy; `evaluate` returns finite numeric score. Positive integer tick limit. After each tick priority is failure, goal, timeout. |
| `configure_metrics` | `configure_metrics(metadata)` | Dict keyed only by allowed metrics. Each value is metadata dict; `direction` is `minimize`, `maximize` or `neutral` (default neutral). Other metadata are retained. |
| `metric_info` | `metric_info()` | Shallow copied metadata dict. |
| `is_done` | `is_done()` | Whether status is no longer `running`. |
| `result` | `result()` | Snapshot dict: `status`, `done`, `score`, `ticks`, `seed`, `parameters`, `metrics`, `observations`. |
| `stop` | `stop()` | Marks a running run `stopped`; returns done flag. |
| `configure_trace` | `configure_trace(enabled=True, limit=500)` | Enables/disables bounded decision snapshots; `limit` must be positive integer. |
| `trace` | `trace()` | Copied retained trace entries; each has tick range, action, reason, before/after observations and metrics, and status. |
| `trace_info` | `trace_info()` | `enabled`, `limit`, retained `count`, lifetime `total`, `dropped`, `truncated`. |
| `clear_trace` | `clear_trace()` | Removes entries and resets trace counters; no return value. |

Actions/steps after terminal status raise `RuntimeError`. Trace is off by default. `action()` adds a zero-tick entry when enabled; `advance()` does not represent an agent decision and adds none. `result()` contains status, done, score, ticks, seed, parameters, metrics and observations; it does not contain trace data. Returned observations, metrics and trace data are snapshots, not live model references. Configuration methods remain callable after completion; reset starts a new run with the retained configuration.

## AgentComparison

```python
comparison = AgentComparison(environment)
comparison.add(name, strategy)
rows = comparison.run(seeds, max_ticks, decision_ticks)
```

Each callable strategy receives a copied observation dict and returns an allowed action name or `{'action': name, 'reason': short_text}`. If it has a callable `reset()` method, that method is called before each trial. `add()` requires a unique nonempty name and callable. `run()` requires a nonempty seed list/tuple of integers and positive integer tick budgets. Strategies run sequentially, each against every supplied seed, shared environment start parameters and identical maximum/decision tick budgets. Results are ordered by registration then seed. The comparison temporarily applies the lower of its `max_ticks` budget and the environment evaluation limit; it restores the prior evaluation configuration afterward. Trace entries are not copied into result rows; the environment retains the most recent trial's trace until the next reset.

Public methods: `add(name,strategy)` registers; `run(seeds,max_ticks,decision_ticks)` runs and returns copied result rows; `results()` returns copied current rows; `summary()` groups status counts, mean ticks, optional score min/max/mean and numeric metric min/max/mean; `clear()` clears result rows but keeps registered strategies. A strategy error is raised as `RuntimeError` naming the strategy and seed. The comparison does not rank or declare a winner.

## Minimal runnable headless example

Run the following as a standalone Python script from an environment where the six frameCraft source modules are importable:

```python
import frameCraftSim as sim
from frameCraftAgent import AgentEnvironment, AgentComparison

spec = {
    'schemaVersion': '0.1',
    'world': {'gravity': [0, 0], 'fixed_dt': 0.1},
    'variables': {'served': {'default': 0}},
    'objects': [],
    'actions': {'serve': [{'type': 'addVariable', 'variable': 'served', 'amount': 1}]}
}
model = sim.Simulation(spec)
env = AgentEnvironment(model, ['serve'], ['time'], ['served'])
env.configure_metrics({'served': {'unit': 'vehicles', 'direction': 'maximize'}})
env.configure_trace(enabled=True, limit=8)
env.reset(seed=17)
env.step('serve', ticks=2, reason='A queued vehicle is waiting.')
print(env.observe(), env.measure(), env.trace())

comparison = AgentComparison(env)
comparison.add('local', lambda obs: {'action': 'serve', 'reason': 'Serve next.'})
print(comparison.run([17, 18], max_ticks=6, decision_ticks=2))
print(comparison.summary())
```

## ExperimentSeries vs AgentComparison

`frameCraftSim.ExperimentSeries` runs parameterized repetitions/sweeps by resetting a Simulation and letting its normal update loop run for a duration; it is suited to controlled parameter experiments such as heating setpoints. `AgentComparison` instead invokes controller callables between bounded agent steps, with fixed shared seeds and tick budgets. It does not sweep parameters or replace ExperimentSeries. Do not run both orchestration mechanisms on the same simulation concurrently.
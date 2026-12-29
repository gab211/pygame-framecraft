# Traffic Agent and Strategy Comparison

## Purpose
Compare a fixed signal schedule with a queue-aware controller using reproducible arrivals, bounded queues and measured wait/throughput.

## Architecture
The model owns arrival generation, queue state, service and legal signal transitions. `AgentEnvironment` exposes only scalar observations, declared action names and declared metrics. A strategy reads a copied observation dict and returns an action name or `{'action': name, 'reason': short_explanation}`. Keep the decision interval bounded and use `AgentComparison` with the exact same seed list, parameters and tick budgets for every strategy. Adaptive control is not guaranteed to win.

## Minimal executable controller comparison
```python
import frameCraftSim as sim
from frameCraftAgent import AgentEnvironment, AgentComparison

spec = {
    'schemaVersion': '0.1',
    'world': {'gravity': [0, 0], 'fixed_dt': 0.1},
    'variables': {'served': {'default': 0}},
    'objects': [],
    'actions': {'keep': [], 'switch': []}
}
model = sim.Simulation(spec)
env = AgentEnvironment(model, ['keep', 'switch'],
                       ['time'], ['served'])
env.configure_evaluation(max_ticks=100)
env.configure_metrics({'served': {'unit': 'vehicles', 'direction': 'maximize'}})
env.configure_trace(enabled=True, limit=100)

def fixed(observations):
    return {'action': 'keep', 'reason': 'Fixed phase duration remains active.'}

comparison = AgentComparison(env)
comparison.add('fixed', fixed)
comparison.run([11, 12], max_ticks=100, decision_ticks=5)
print(comparison.results())
print(comparison.summary())
```

Declare at least `queue_ns`, `queue_ew`, phase and time observations; metrics for mean and maximum wait plus served vehicles. The environment requires each selected field to exist in `Simulation.measure()` and be scalar. If wait metrics are derived by custom model state, expose them through declared Sim variables/measurements; do not assume arbitrary Python model attributes are visible to the adapter. `step(action,ticks,reason)` advances bounded fixed ticks and remains paused. `configure_evaluation` callbacks use `(observations, metrics)`; comparison budgets can end a trial with `timeout`. `AgentComparison` rows contain metrics, observations and run metadata, not traces; use `comparison.environment.trace()` for the latest trial's decision explanations.

`AgentComparison` is not a parameter sweep. Use `ExperimentSeries` for repeated/swept simulation parameters; use `AgentComparison` for policies acting on the same initial conditions.
# SimSpec 0.1 schema reference

This reference reflects `frameCraftSim.CATALOG` and runtime validation. Dictionaries reject unknown keys. Top-level required fields are `schemaVersion` (must equal string `"0.1"`) and `objects` (list); defaults are applied for optional configuration. Exact checks are enforced by `validate`, not by a separate schema.

## Accepted keys

Top-level: `schemaVersion,title,world,view,parameters,variables,objects,seed,randomSources,forces,controls,actions,events,measurements,tasks,presets,paused`.
`world`: `gravity,fixed_dt,max_steps,bounds,max_bodies`.
`view`: `window,scale,origin,background,fps`.
`parameter`: `default,min,max,step,label,unit`; `variable`: `default`.
`object`: `id,type,position,velocity,mass,radius,size,vertices,angle,static,restitution,friction,drag,gravity_scale,collision,sensor,color,angular_velocity,fixed_rotation,angular_damping,inertia`.
`force` keys depend on force type: spring `{type,a,b,stiffness,rest_length,damping}`, pairGravity `{type,G,softening}`, constant `{type,target,force}`.
`control`: `label,action,keys`.
`action`: `type,target,value,parameter,speed,angle,variable,amount,effect,position,intensity,size,duration,direction,colors,source`.
`randomSource`: `values,weights`.
`event`: `on,phase,body,other,min_impulse,min_approach_speed,after,interval,actions`.
| `measurement` | `id,source,unit` |

## Types, defaults and validation

Object `type` selects circle, box or polygon geometry; IDs identify bodies. Position/velocity are 2-vectors; polygon `vertices` are local 2D vertices; box `size` is width/height. Physical values follow Physics units (m, s, kg; y-up). Material values include restitution (0–1), nonnegative friction/drag/damping and positive mass/dimensions/inertia; booleans control static/collision/sensor/fixed rotation. Rotation is degrees and angular velocity degrees/s. Defaults flow into Body/World constructors: gravity `(0,-9.81)`, fixed step `1/60`, max steps `8`, view window `[800,600]`, scale `20`, origin `[20,height-100]`, fps `60`, title `Simulation`, background `[18,24,36]`, and seed default as implemented. Window dimensions are restricted to width 320–1920 and height 240–1080; controls are limited to 12. Positive/nonnegative and finite-number checks are delegated to Physics validation.

Parameters map names to objects with `default` and optional bounds/step/label/unit; variables have `default`. Forces refer to existing bodies/targets and their required properties. Random sources provide `values` and optional corresponding `weights`. Controls refer to declared action names. Events select an event kind/phase and may filter body/other and impulse/approach thresholds; `after`/`interval` configure timed events and `actions` is a list of action declarations. Measurements require unique `id` and `source`, with optional descriptive `unit`. `source` is exactly `world.kinetic_energy` or `BODY_ID.FIELD`, where field is `x,y,vx,vy,ax,ay,mass,speed,kinetic_energy,momentum_x,momentum_y`. Do not use `type`, `body`, `axis`, `point`, `direction` or `max_distance` on measurements. Names/references must resolve; malformed vectors, duplicate IDs, unknown types/actions, unknown fields and invalid numeric bounds fail validation.

## Actions

`actions` maps action identifiers to lists of at most 32 operation objects. Valid operation `type` strings are exactly `reset`, `pause`, `resume`, `toggle`, `step`, `setVelocity`, `setPolarVelocity`, `impulse`, `increase`, `decrease`, `setVariable`, `addVariable`, `effect`, and `sampleRandom`. `setVelocity`/`impulse` require target and 2-vector `value`; `setPolarVelocity` requires target, nonnegative `speed` and degree `angle`; `increase`/`decrease` require a defined `parameter` and use its configured `step` (default 1), not an operation `amount`; variable operations require a declared variable and `value` or `amount`; `sampleRandom` requires configured `source` and declared `variable`; `effect` names a built-in effect profile. Controls reference action-list IDs. Event actions use the same operation syntax.

```json
{"type":"pause"}
{"type":"step"}
{"type":"reset"}
{"type":"increase","parameter":"gravity"}
{"type":"decrease","parameter":"gravity"}
{"type":"impulse","target":"ball","value":[0,2]}
{"type":"setVelocity","target":"ball","value":[1,0]}
{"type":"setPolarVelocity","target":"ball","speed":3,"angle":45}
{"type":"setVariable","variable":"score","value":1}
{"type":"effect","effect":"sparks","position":[0,0]}
{"type":"sampleRandom","source":"choice","variable":"result"}
```

The runtime's action dispatcher and `CATALOG` are the final authority; unsupported operation/type combinations raise rather than being silently extended. See [examples](examples.md) for whole-config validation.
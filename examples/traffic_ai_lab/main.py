# -*- coding: utf-8 -*-
"""Traffic AI Lab: compare a fixed signal with a queue-aware agent."""
import frameCraft as fc
import frameCraftGFX as gfx
import frameCraftUI as ui
import frameCraftSim as sim
from frameCraftAgent import AgentEnvironment, AgentComparison

W, H = 960, 620
DT = 0.1
DECISION_TICKS = 5
MAX_TICKS = 300
SEEDS = (13, 29, 41)
CYAN = (69, 211, 221)
WHITE = (235, 243, 250)
MUTED = (150, 170, 190)
GREEN = (83, 218, 145)
AMBER = (255, 177, 69)


def optional_param(name, default):
    try:
        provider = getattr(__builtins__, 'param', None)
        if isinstance(__builtins__, dict):
            provider = __builtins__.get('param')
        return provider(name, default) if provider is not None else default
    except Exception:
        return default


def publish_measure(name, value):
    try:
        provider = getattr(__builtins__, 'measure', None)
        if isinstance(__builtins__, dict):
            provider = __builtins__.get('measure')
        if provider is not None:
            provider(name, value)
    except Exception:
        pass


class TrafficModel(object):
    """Two queues, reproducible arrivals and one vehicle served per green tick."""
    def reset(self, seed=13):
        self.seed = seed
        self.rng = sim.Simulation({'schemaVersion': '0.1', 'seed': seed,
                                   'world': {'gravity': [0, 0], 'fixed_dt': DT},
                                   'objects': []}).random
        self.time = 0.0
        self.phase = 0
        self.phase_started = 0.0
        self.queues = [0, 0]
        self.waits = []
        self.served = 0
        self.total_wait = 0.0
        self.max_wait = 0.0
        self.next_arrival = [0.0, 0.0]
        self.interval = [0.0, 0.0]
        self._schedule(0)
        self._schedule(1)

    def _schedule(self, direction):
        gap = self.rng.choice((1.1, 1.3, 1.5, 1.7))
        self.interval[direction] = gap
        self.next_arrival[direction] = self.time + gap

    def set_phase(self, phase):
        if phase in (0, 1) and phase != self.phase:
            self.phase = phase
            self.phase_started = self.time

    def step(self):
        self.time += DT
        for direction in (0, 1):
            while self.time >= self.next_arrival[direction]:
                self.queues[direction] += 1
                self.waits.append([direction, self.time])
                self.next_arrival[direction] += self.interval[direction]
        lane = self.phase
        if self.queues[lane] > 0:
            self.queues[lane] -= 1
            for vehicle in self.waits:
                if vehicle[0] == lane:
                    waited = self.time - vehicle[1]
                    self.total_wait += waited
                    self.max_wait = max(self.max_wait, waited)
                    self.waits.remove(vehicle)
                    break
            self.served += 1

    def metrics(self):
        mean = self.total_wait / self.served if self.served else 0.0
        return {'mean_wait': mean, 'max_wait': self.max_wait, 'served': self.served}


def fixed_strategy(observations):
    phase = int(observations.get('phase', 0))
    desired = 1 - phase if observations.get('elapsed', 0.0) - observations.get('phase_started', 0.0) >= 8.0 else phase
    return {'action': 'ns' if desired == 0 else 'ew',
            'reason': 'Fester 8-s-Phasenplan; Richtung %s.' %
            ('Nord-Sued' if desired == 0 else 'Ost-West')}


def adaptive_strategy(observations):
    ns = observations.get('queue_ns', 0)
    ew = observations.get('queue_ew', 0)
    phase = int(observations.get('phase', 0))
    elapsed = observations.get('elapsed', 0.0)
    phase_started = observations.get('phase_started', 0.0)
    desired = 0 if ns >= ew else 1
    if desired != phase and elapsed - phase_started < 1.0:
        desired = phase
    reason = ('Nord-Sued hat die laengere/gleich lange Warteschlange.' if desired == 0
              else 'Ost-West hat die laengere Warteschlange.')
    return {'action': 'ns' if desired == 0 else 'ew', 'reason': reason}


def make_agent_environment():
    """Bridge the queue model into the documented scalar agent API."""
    spec = {'schemaVersion': '0.1', 'title': 'Traffic agent adapter', 'seed': 13,
            'world': {'gravity': [0, 0], 'fixed_dt': DT},
            'variables': {'queue_ns': {'default': 0}, 'queue_ew': {'default': 0},
                          'phase': {'default': 0}, 'phase_started': {'default': 0},
                          'elapsed': {'default': 0}, 'mean_wait': {'default': 0},
                          'max_wait': {'default': 0}, 'served': {'default': 0}},
            'objects': [],
            'actions': {'ns': [{'type': 'setVariable', 'variable': 'phase', 'value': 0}],
                        'ew': [{'type': 'setVariable', 'variable': 'phase', 'value': 1}]}}
    simulation = sim.Simulation(spec)
    original_reset = simulation.reset
    original_step = simulation.single_step
    traffic = TrafficModel()

    def reset_model():
        original_reset()
        traffic.reset(simulation.seed)
        simulation.vars.update({'queue_ns': 0, 'queue_ew': 0, 'phase': 0,
                                'phase_started': 0.0, 'elapsed': 0.0,
                                'mean_wait': 0.0, 'max_wait': 0.0, 'served': 0})
        simulation._ticks = 0
        simulation._sample()

    def step_model():
        original_step()
        traffic.set_phase(int(simulation.vars['phase']))
        traffic.step()
        values = traffic.metrics()
        simulation.vars.update({'queue_ns': traffic.queues[0],
                                'queue_ew': traffic.queues[1],
                                'phase': traffic.phase,
                                'phase_started': traffic.phase_started,
                                'elapsed': traffic.time,
                                'mean_wait': values['mean_wait'],
                                'max_wait': values['max_wait'],
                                'served': values['served']})
        simulation._ticks += 1

    simulation.reset = reset_model
    simulation.single_step = step_model
    environment = AgentEnvironment(
        simulation, ['ns', 'ew'],
        ['queue_ns', 'queue_ew', 'phase', 'phase_started', 'elapsed'],
        ['mean_wait', 'max_wait', 'served'])
    environment.configure_metrics({
        'mean_wait': {'unit': 's', 'direction': 'minimize'},
        'max_wait': {'unit': 's', 'direction': 'minimize'},
        'served': {'unit': 'vehicles', 'direction': 'maximize'}})
    environment.configure_trace(enabled=True, limit=80)
    environment.configure_evaluation(max_ticks=MAX_TICKS)
    return environment


class TrafficLab(object):
    def __init__(self):
        self.model = TrafficModel()
        self.model.reset()
        self.paused = True
        self.strategy = str(optional_param('traffic_strategy', 'adaptive'))
        if self.strategy not in ('fixed', 'adaptive'):
            self.strategy = 'adaptive'
        self.last_reason = 'Noch keine Entscheidung.'
        self.comparison = self.compare()

    def compare(self):
        comparison = AgentComparison(make_agent_environment())
        comparison.add('fixed', fixed_strategy)
        comparison.add('adaptive', adaptive_strategy)
        return comparison.run(SEEDS, max_ticks=MAX_TICKS,
                              decision_ticks=DECISION_TICKS)

    def reset(self):
        self.model.reset()
        self.paused = True
        self.last_reason = 'Zurueckgesetzt.'

    def update(self, dt):
        if self.paused:
            return
        count = min(5, max(1, int(dt / DT) + 1))
        for unused in range(count):
            observations = {'queue_ns': self.model.queues[0],
                            'queue_ew': self.model.queues[1],
                            'phase': self.model.phase,
                            'phase_started': self.model.phase_started,
                            'elapsed': self.model.time}
            strategy = fixed_strategy if self.strategy == 'fixed' else adaptive_strategy
            choice = strategy(observations)
            self.model.set_phase(0 if choice['action'] == 'ns' else 1)
            self.last_reason = choice['reason']
            self.model.step()


def draw_intersection(entity):
    parts = [gfx.P_RECT(-250, -52, 500, 104, fill=(56, 67, 80), z=0,
                        anchor='topleft'),
             gfx.P_RECT(-52, -165, 104, 330, fill=(56, 67, 80), z=0,
                        anchor='topleft'),
             gfx.P_RECT(-250, -2, 500, 4, fill=(218, 222, 220), z=1,
                        anchor='topleft'),
             gfx.P_RECT(-2, -165, 4, 330, fill=(218, 222, 220), z=1,
                        anchor='topleft')]
    gfx.set_gfx(entity, parts)


def main():
    fc.GAME('frameCraft | Traffic AI Lab', window=(W, H), fps=60,
            background=(14, 23, 36))
    fc.SCENE('traffic_ai')

    @fc.SCENE_BUILD('traffic_ai')
    def build(ctx):
        lab = TrafficLab()
        for key, names in (('start', ['space']), ('reset', ['r']), ('strategy', ['tab'])):
            fc.BIND(key, names)
        crossing = fc.ENTITY('traffic_ai_crossing', (270, 350))
        draw_intersection(crossing)

        def update(frame):
            if frame.pressed('start'):
                lab.paused = not lab.paused
            if frame.pressed('reset'):
                lab.reset()
            if frame.pressed('strategy'):
                lab.strategy = 'fixed' if lab.strategy == 'adaptive' else 'adaptive'
                lab.reset()
            lab.update(min(0.05, max(0.0, frame.dt)))
            m = lab.model
            values = m.metrics()
            publish_measure('mean_wait_seconds', values['mean_wait'])
            publish_measure('max_wait_seconds', values['max_wait'])
            publish_measure('vehicles_served', values['served'])
            active = GREEN if m.phase == 0 else AMBER
            ui.UI_TEXT('traffic_ai_title', 24, 18, 'TRAFFIC  /  KI ALS HANDELNDER AGENT',
                       size=23, color=CYAN)
            ui.UI_TEXT('traffic_ai_question', 26, 54,
                       'Kann adaptives Schalten Wartezeit senken?', size=17, color=WHITE)
            ui.UI_TEXT('traffic_ai_strategy', 545, 112,
                       'Strategie: '+lab.strategy.upper()+' | '+('PAUSE' if lab.paused else 'LAEUFT'),
                       size=19, color=active)
            ui.UI_TEXT('traffic_ai_queues', 545, 160,
                       'Nord-Sued: %d Fahrzeuge' % m.queues[0], size=18, color=WHITE)
            ui.UI_TEXT('traffic_ai_queues2', 545, 191,
                       'Ost-West: %d Fahrzeuge' % m.queues[1], size=18, color=WHITE)
            ui.UI_TEXT('traffic_ai_phase', 545, 232,
                       'Gruen: '+('Nord-Sued' if m.phase == 0 else 'Ost-West'),
                       size=18, color=active)
            ui.UI_TEXT('traffic_ai_metrics', 545, 275,
                       'Zeit %.1f s | Durchsatz %d' % (m.time, m.served),
                       size=17, color=WHITE)
            ui.UI_TEXT('traffic_ai_reason', 545, 330, 'Letzte Begruendung:',
                       size=16, color=CYAN)
            ui.UI_TEXT('traffic_ai_reason2', 545, 355, lab.last_reason,
                       size=14, color=MUTED)
            ui.UI_TEXT('traffic_ai_comparison', 545, 415,
                       'AgentComparison: Seeds 13, 29, 41; %d Ticks' % MAX_TICKS,
                       size=15, color=WHITE)
            y = 444
            for name in ('fixed', 'adaptive'):
                rows = [row for row in lab.comparison if row.get('strategy') == name]
                mean_wait = sum(row['metrics']['mean_wait'] for row in rows) / float(len(rows) or 1)
                max_wait = sum(row['metrics']['max_wait'] for row in rows) / float(len(rows) or 1)
                served = sum(row['metrics']['served'] for row in rows) / float(len(rows) or 1)
                ui.UI_TEXT('traffic_ai_result_'+name, 545, y,
                           '%s: wait %.2f s | max %.2f s | durch %.1f' %
                           (name, mean_wait, max_wait, served), size=14,
                           color=GREEN if name == 'adaptive' else WHITE)
                y += 24
            ui.UI_TEXT('traffic_ai_controls', 24, 565,
                       'SPACE Start/Pause | TAB Strategie | R Reset', size=16, color=MUTED)
        fc.RULE(update)
    fc.START_STANDALONE('traffic_ai')


if __name__ == '__main__':
    main()
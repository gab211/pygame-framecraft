# -*- coding: utf-8 -*-
"""Smart Home: compare simple heating policies and comfort."""
import frameCraft as fc
import frameCraftGFX as gfx
import frameCraftUI as ui

W, H = 960, 600
BG = (14, 23, 36)
WHITE = (235, 243, 250)
MUTED = (150, 170, 190)
CYAN = (66, 207, 220)
ORANGE = (255, 166, 74)
GREEN = (83, 218, 145)
RED = (247, 91, 103)
DT = 1.0
COMFORT_BAND = 1.0


def optional_param(name, default):
    """Use a host-provided param only when present; local runs keep defaults."""
    try:
        provider = getattr(__builtins__, 'param', None)
        if isinstance(__builtins__, dict):
            provider = __builtins__.get('param')
        if provider is not None:
            return provider(name, default)
    except Exception:
        pass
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


class HouseModel(object):
    """One-room energy-balance model; temperature is advanced by explicit dt."""
    def __init__(self, target=20.0, heat_power=3.0, loss=0.16, outside=-2.0):
        self.initial = {'target': float(target), 'heat_power': float(heat_power),
                        'loss': float(loss), 'outside': float(outside)}
        self.reset()

    def reset(self):
        self.inside = 16.0
        self.time = 0.0
        self.energy = 0.0
        self.comfort_error = 0.0
        self.heating = False
        self.started_heating = False

    def step(self, dt, strategy):
        p = self.initial
        if strategy == 'steady':
            self.heating = (self.inside < p['target'] + 0.25 if self.heating
                            else self.inside < p['target'] - 0.25)
        else:
            if not self.started_heating:
                self.heating = True
                self.started_heating = True
            else:
                self.heating = (self.inside < p['target'] + 0.8 if self.heating
                                else self.inside < p['target'] - 0.8)
        heat = p['heat_power'] if self.heating else 0.0
        loss = p['loss'] * (self.inside - p['outside'])
        self.inside += (heat - loss) * dt
        self.energy += heat * dt / 3600.0
        self.comfort_error += abs(self.inside - p['target']) * dt / 3600.0
        self.time += dt

    def run(self, strategy, seconds):
        self.reset()
        ticks = int(seconds / DT)
        for unused in range(ticks):
            self.step(DT, strategy)
        return {'energy': self.energy, 'comfort_error': self.comfort_error,
                'inside': self.inside, 'time': self.time}


class SmartHomeLab(object):
    def __init__(self):
        self.parameters = {
            'target': float(optional_param('target_temperature', 20.0)),
            'heat_power': float(optional_param('heating_power', 5.0)),
            'loss': float(optional_param('heat_loss', 0.08)),
            'outside': float(optional_param('outside_temperature', -2.0))}
        self.reset()

    def reset(self):
        self.model = HouseModel(self.parameters['target'], self.parameters['heat_power'],
                                self.parameters['loss'], self.parameters['outside'])
        self.paused = True
        self.strategy = 'steady'
        self.results = self.compare()

    def compare(self):
        rows = []
        for strategy in ('steady', 'wide_band'):
            model = HouseModel(self.parameters['target'], self.parameters['heat_power'],
                               self.parameters['loss'], self.parameters['outside'])
            rows.append({'strategy': strategy, 'values': model.run(strategy, 3600.0)})
        return rows

    def update(self, dt):
        if not self.paused:
            # A bounded number of fixed model ticks per rendered frame.
            for unused in range(4):
                if self.model.time >= 3600.0:
                    self.paused = True
                    break
                self.model.step(DT, self.strategy)


def house_parts(heating):
    roof = (gfx.P_POLY([(-145, -30), (0, -125), (145, -30)], fill=(77, 104, 132), z=1),
            gfx.P_RECT(-118, -30, 236, 145, fill=(225, 232, 224), z=0,
                       anchor='topleft'),
            gfx.P_RECT(-88, -3, 42, 48, fill=(77, 161, 197), z=2,
                       anchor='topleft'),
            gfx.P_RECT(48, -3, 42, 48, fill=(77, 161, 197), z=2,
                       anchor='topleft'),
            gfx.P_RECT(-54, 80, 108, 12,
                       fill=ORANGE if heating else (91, 111, 128), z=2,
                       anchor='topleft'))
    return list(roof)


def main():
    fc.GAME('frameCraft | Smart Home AI Lab', window=(W, H), fps=60, background=BG)
    fc.SCENE('smart_home_ai')

    @fc.SCENE_BUILD('smart_home_ai')
    def build(ctx):
        lab = SmartHomeLab()
        for key, names in (('start', ['space']), ('reset', ['r']),
                           ('strategy', ['tab'])):
            fc.BIND(key, names)
        house = fc.ENTITY('smart_house', (260, 335))
        gfx.set_gfx(house, house_parts(False))
        panel = fc.ENTITY('smart_panel', (0, 0))
        ui.Panel('smart_panel_bg', (490, 120, 420, 400), panel,
                 title='Energy & comfort', style={'bg': (24, 37, 54), 'border': (53, 78, 99)})

        def update(frame):
            if frame.pressed('start'):
                lab.paused = not lab.paused
            if frame.pressed('strategy'):
                lab.strategy = 'wide_band' if lab.strategy == 'steady' else 'steady'
            if frame.pressed('reset'):
                lab.reset()
            lab.update(min(0.05, max(0.0, frame.dt)))
            model = lab.model
            gfx.set_gfx(house, house_parts(model.heating))
            publish_measure('energy_kwh', model.energy)
            publish_measure('comfort_error_degree_hours', model.comfort_error)
            publish_measure('inside_temperature_c', model.inside)
            ui.UI_TEXT('smart_title', 28, 20, 'SMART HOME  /  KI ALS EXPERIMENTATOR',
                       size=23, color=CYAN)
            ui.UI_TEXT('smart_question', 30, 57,
                       'Energie senken, ohne den Wohnkomfort deutlich zu verschlechtern?',
                       size=17, color=WHITE)
            ui.UI_TEXT('smart_inside', 80, 185, 'Innen  %.1f C' % model.inside,
                       size=21, color=WHITE)
            ui.UI_TEXT('smart_outside', 80, 215,
                       'Aussen  %.1f C' % lab.parameters['outside'], size=17, color=CYAN)
            ui.UI_TEXT('smart_heater', 168, 405,
                       'HEIZUNG: '+('AN' if model.heating else 'AUS'), size=19,
                       color=ORANGE if model.heating else MUTED)
            ui.UI_TEXT('smart_state', 30, 500,
                       ('PAUSE' if lab.paused else 'LAEUFT')+
                       ' | SPACE Start/Pause | TAB Strategie | R Reset', size=16, color=MUTED)
            ui.UI_TEXT('smart_live', 515, 155,
                           'Ziel %.1f C | Leistung %.1f kW | Verlust %.2f kW/C' %
                       (lab.parameters['target'], lab.parameters['heat_power'],
                        lab.parameters['loss']), size=16, color=WHITE)
            ui.UI_TEXT('smart_live2', 515, 185,
                           'Zeit %.0f min | Energie %.2f kWh | Komfortabweichung %.2f C*h' %
                       (model.time / 60.0, model.energy, model.comfort_error),
                       size=15, color=GREEN)
            for i, row in enumerate(lab.results):
                values = row['values']
                ui.UI_TEXT('smart_result_'+str(i), 515, 260+i*82,
                           '%s: %.2f kWh | Komfort %.2f C*h | Ende %.1f C' %
                           (row['strategy'], values['energy'], values['comfort_error'],
                            values['inside']), size=17,
                           color=ORANGE if row['strategy'] == lab.strategy else WHITE)
            ui.UI_TEXT('smart_explain', 515, 430,
                           'steady: enger Sollwertbereich; wide_band: groesserer Schaltbereich.',
                       size=14, color=MUTED)
        fc.RULE(update)
    fc.START_STANDALONE('smart_home_ai')


if __name__ == '__main__':
    main()
# Smart Home AI Lab

Ein didaktisches Ein-Raum-Wärmemodell vergleicht eine enge Heizregel (`steady`) mit einem breiteren Hystereseband (`wide_band`). Die Modellgleichung ist bewusst einfach: `dT/dt = (Heizleistung - Wärmeverlustkoeffizient * (Innen - Außen))`; Leistung wird als kW, Zeit als Sekunden, Verbrauch als kWh und Komfortabweichung als Gradstunden ausgewiesen.

## Start und Bedienung

Vom Repository-Root: `python examples/smart_home_ai_lab/main.py`.

- Leertaste: Start/Pause
- Tab: Heizstrategie im interaktiven Lauf wechseln
- R: reproduzierbarer Reset

Das Modell bietet Zieltemperatur, Heizleistung, Wärmeverlustkoeffizient und Außentemperatur. Optional vorhandenes Host-`param(name, default)` kann Startparameter setzen; ohne Host-Builtin gelten lokale Defaults. Das ist keine frameCraft-API. Ergebniswerte werden optional über ein verfügbares Host-`measure(name, value)` gemeldet.

Der Vergleich verwendet für beide Policies die gleichen Parameter, Anfangstemperatur und 60-Minuten-Dauer. Die Modellrechnung ist headless testbar. Renderer-/CodeRoom-Abnahme steht aus.
# Traffic AI Lab

Renderer und Queue-Modell sind getrennt. Das Modell hat zwei konkurrierende Zufahrten, reproduzierbar seedbare Fahrzeugankünfte, Wartezeiten, eine 0.1-s Simulationsschrittweite und je einen Durchsatz pro grünem Tick. Das Signalmodell schaltet nur zwischen den zwei gegenseitig ausschließenden Phasen.

## Start und Bedienung

Vom Repository-Root: `python examples/traffic_ai_lab/main.py`.

- Leertaste: Start/Pause
- Tab: feste/adaptive Strategie wechseln
- R: Reset

Die Vergleichsläufe nutzen die öffentliche `AgentEnvironment`-/`AgentComparison`-API, dieselben Seeds (13, 29, 41), 300 Ticks und 5-Tick-Entscheidungsintervalle. Die adaptive Strategie entscheidet lokal anhand der Warteschlangen, liefert `reason`; ein externer Dienst ist nicht nötig. Das Beispiel ist kein realistischer Verkehrsplaner.

Die Library enthält keine Implementierungen von CodeRoom `param()` oder `measure()`; ihre Builtins werden nur optional und mit lokalem Fallback angesprochen. Visuelle CodeRoom-/Skulpt-Abnahme steht aus.
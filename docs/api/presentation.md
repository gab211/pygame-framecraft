# frameCraft Presentation API

Implementiert sind Textfolien (`title`, `content`, `two_columns`), JSON-Präsentationen und interaktive `simulation`-Folien. Bilder, Charts und CSV sind noch nicht implementiert. Die Browser-/CodeRoom-Studio-Kompatibilität ist noch nicht geprüft.

## Präsentation und Navigation

`Presentation(title="", slides=None, theme=None, size=(1280, 720), fps=60, asset_root=".")` nimmt `Slide`-Objekte entgegen. `add(slide)` ergänzt vor dem Start eine Folie. `start()` validiert das Deck, registriert frameCraft-Szenen und ruft blockierend `frameCraft.START()` auf. Es gibt keine zusätzliche Eventloop. `next()`, `previous()` und `goto(slide_id)` merken einen Wechsel für den sicheren Core-Updatepunkt vor. PageDown/PageUp sind ausschließlich für Foliennavigation vorgesehen. `stop()` beendet den Lauf; der Core-Shutdown-Hook ruft ihn ebenfalls auf.

Lesbare Zustände sind `index`, `current_id`, `current_slide`, `slide_count`, `is_running` und `elapsed`. IDs müssen eindeutig und nicht leer sein. `PresentationTheme` unterstützt `dark` und `light` sowie Farben, Font, Schriftgrößen und Rand.

## Adaptive Typografie und Scrollen

Die Schriftgrößen werden beim Folienaufbau und bei Fenstergrößenänderungen anhand der Fontmetriken und Textumbrüche angepasst. Bei 1280×720 und Standard-Theme liegen die Bereiche für Titel bei 56–88, Untertitel bei 30–42, Inhaltsüberschriften bei 44–64 und Fließtext bei 26–42 Pixeln. Individuelle Theme-Schriftgrößen skalieren diese Bereiche proportional. Bei zwei Spalten bestimmt der umfangreichere Inhalt die gemeinsame Textgröße; Absatzabstände und Aufzählungseinzüge werden berücksichtigt.

Passt der Inhalt einer `content`- oder `two_columns`-Folie auch bei minimaler Schriftgröße nicht vollständig, lässt er sich mit Mausrad oder Pfeil hoch/runter vertikal scrollen. Die Überschrift bleibt stehen, beide Spalten scrollen synchron und eine Markierung in der Akzentfarbe zeigt die Position. Beim Folienwechsel beginnt der Inhalt wieder oben; bei Resize werden die Grenzen neu berechnet. Titelfolien und Simulationsfolien scrollen nicht. Simulationen erhalten Eingaben weiterhin unverändert.

## JSON-Präsentationen (Schema 1.0)

```python
from frameCraftPresentation import Presentation
from ball import BallExperiment

deck = Presentation.from_json("examples/presentation_json/presentation.json",
                              simulations={"ball": BallExperiment})
deck.start()
```

Der Pfad wird wie angegeben über das Python-Dateisystem geöffnet (relative Pfade beziehen sich auf das aktuelle Arbeitsverzeichnis). Das Beispiel wird vom Repository-Wurzelverzeichnis gestartet. JSON importiert und startet keinen Python-Code; das optionale `simulations`-Dictionary ordnet Namen explizit parameterlosen Factories zu. Erst beim Betreten wird die Factory aufgerufen; bei erneutem Betreten entsteht eine neue Instanz. Der Rückgabewert muss ein `SimulationAdapter` sein.

Das Wurzelobjekt erlaubt ausschließlich `schemaVersion` (erforderlich, `"1.0"`), `slides` (erforderliches nicht leeres Array), `title` (String, Standard `""`), `size` (Array aus zwei positiven Ganzzahlen, Standard `[1280, 720]`) und `theme` (Objekt). Theme-Felder: `preset` (`dark` oder `light`, Standard `dark`), `background`, `foreground`, `accent` (RGB-Arrays aus drei Ganzzahlen 0–255), `font` (String), `title_size`, `body_size` (positive Ganzzahlen), `margin` (nichtnegative Ganzzahl). Nicht angegebene Theme-Werte verwenden die bestehenden Theme-Standards.

Jede Folie benötigt eine eindeutige, nicht leere String-`id` und ein `layout`; `title` ist optionaler String. Zusätzlich sind je Layout ausschließlich folgende Felder zulässig:

| Layout | Zusätzliche Felder |
| --- | --- |
| `title` | `subtitle` (String) |
| `content` | `text` (String) oder `bullets` (Array von Strings) |
| `two_columns` | `text` oder `bullets` und `right_text` oder `right_bullets` (gleiche Typen) |
| `simulation` | `simulation` (erforderlicher, nicht leerer Name im Mapping) |

Leere optionale Felder (z. B. `text: ""` oder `bullets: []`) werden ignoriert. Sind `text` und `bullets` (bzw. `right_text` und `right_bullets`) gleichzeitig befüllt, werden die Stichpunkte dargestellt und eine Warnung mit der Folien-ID ausgegeben. Unbekannte zusätzliche Eigenschaften werden ignoriert und protokolliert.

Fehlertoleranz betrifft ausschließlich den JSON-Lader: Semantisch fehlerhafte Folien (z. B. unbekanntes Layout, falscher Typ, nicht implementierte Bilder/Charts, unbekannte Simulation) werden an ihrer Position durch eine Hinweisfolie ersetzt. Alle übrigen Folien bleiben navigierbar. Simulationen werden nie automatisch importiert; nur Einträge im `simulations`-Dictionary sind gültig. Bei syntaktisch ungültigem JSON oder nicht unterstützter `schemaVersion` wird ein `ValueError` mit verständlicher Meldung ausgelöst. Die JSON-Datei wird niemals verändert.

## Simulationsadapter

```python
import frameCraft as fc
from frameCraftPresentation import Presentation, Slide, SimulationAdapter

class Experiment(SimulationAdapter):
    def enter(self, context):
        self.paused = False
        def update(frame):
            if not self.paused:
                pass  # Hier vorhandene Simulation fortschreiben.
        fc.RULE(update)

    def pause(self):
        self.paused = True

    def resume(self):
        self.paused = False

    def reset(self):
        pass  # Hier den Anfangszustand der Simulation herstellen.

    def leave(self):
        pass  # Hier externe, adaptereigene Ressourcen freigeben.

deck = Presentation(slides=[
    Slide("experiment", "simulation", "Experiment", simulation=Experiment),
])
deck.start()
```

`simulation` muss bei diesem Layout eine parameterlose Factory sein, die eine neue `SimulationAdapter`-Instanz zurückgibt. Andere Layouts akzeptieren kein `simulation`. `enter(context)` erhält den echten frameCraft-Kontext und kann Entities, Regeln und UI registrieren. Die Basisklasse stellt leere `enter`, `pause`, `resume`, `reset` und `leave` bereit; eigene `update`-/`draw`-Methoden oder eine Eventloop sind nicht erforderlich. Ein vorhandenes `frameCraftSim.Simulation` kann beispielsweise durch eine `RULE` mit `simulation.update(context.dt)` aktualisiert werden.

Beim Wechsel wird zuerst der aktive Adapter verlassen, dann die neue Szene gebaut und gegebenenfalls eine neue Instanz erzeugt und betreten. Die Core-Szeneninitialisierung setzt szenenlokale Regeln, Entities und UI zurück. Erneutes Betreten erzeugt eine frische Instanz; es gibt keine Zustandswiederherstellung. `leave()` wird pro Instanz höchstens einmal aufgerufen, auch bei Shutdown oder fehlgeschlagenem `enter()`. `deck.pause_simulation()`, `resume_simulation()` und `reset_simulation()` delegieren an den aktiven Adapter und tun auf normalen Folien nichts. Die Pausenlogik muss der Adapter selbst implementieren; die Core-Laufzeit wird nicht angehalten.

Factory-/`enter()`-Fehler beenden den Start bzw. Szenenwechsel mit einem Fehler; nach einem fehlgeschlagenen `enter()` wird `leave()` zur Bereinigung versucht. `leave()`-Fehler werden ebenfalls gemeldet, der Adapter wird nicht erneut verlassen. `deck.simulation_error` hält den letzten Lifecycle-Fehler fest. Der bestehende Core-Shutdown-Hook fängt Callback-Ausnahmen ab; ein dort auftretender `leave()`-Fehler wird zusätzlich ausgegeben und in `simulation_error` gespeichert.

## Skalierung und Eingabe

Textfolien und Folienhintergrund verwenden eine proportionale 1280×720-Fläche mit Letterboxing. Simulations-Entities und UI des Core werden **nicht automatisch** in diese Fläche transformiert: Adapter zeichnen in tatsächlichen Fensterpixeln und müssen bei Bedarf `frameCraftUI.Viewport((0, 0, width, height), (0, 0, 1280, 720))` für Positionen, Größen und Resize selbst anwenden. Für logische Pointerkoordinaten erst `viewport.contains(x, y)` prüfen und dann `viewport.to_world(x, y)` verwenden. Core-UI und Virtual Buttons erhalten weiterhin unveränderte Pixelkoordinaten und müssen passend zur Darstellung positioniert werden. PageDown/PageUp sind für das Deck reserviert und sollten nicht von Adaptern gebunden werden; der Core filtert diese Ereignisse nicht aus.

Das vollständige Beispiel `examples/presentation_simulation/main.py` zeigt eine per `RULE` bewegte Kugel und Pfeiltastensteuerung; `examples/presentation_basic/main.py` zeigt klassische Folien.

# frameCraft 1.3 – KI-Labs
## Umsetzungsplan · 29.12.2026

**Stand** · AP 00 abgeschlossen. Nächster Schritt ist AP 01.01, ausschließlich Analyse.

## Was Lernende mit 1.3 untersuchen können

**Smart Home – KI als Experimentator.** Welche Heizstrategie verbraucht bei vergleichbarem Komfort weniger Energie? Die KI ändert zulässige Parameter zwischen den Versuchen, startet Messreihen und begründet ihren Vorschlag anhand von Energieverbrauch und Zeit außerhalb des Komfortbereichs.

**Traffic – KI als handelnder Agent.** Kann eine Ampelsteuerung die Wartezeit verkürzen, ohne eine Zufahrt zu benachteiligen? Ein Agent beobachtet Warteschlangen, entscheidet über die Ampelphase und vergleicht seine Ergebnisse mit einer festen Steuerung. Das Modell erzwingt die zulässigen Phasenwechsel.

Beide Szenarien sollen mit einer einfachen lokalen Strategie ohne KI-Dienst funktionieren. In CodeRoom Studio soll eine angedockte KI über vorhandene WebMCP-Funktionen Experimente durchführen und Ergebnisse auswerten können. Die Anbindung für einzelne Agentenentscheidungen wird separat auf Machbarkeit geprüft.

## Zuständigkeiten

| Arbeitsbereich | Umgebung für Analyse und Umsetzung | Verantwortung |
|---|---|---|
| frameCraft Library | VS Code · Git · Cline · Repository pygame-framecraft | Python-API, Simulationsablauf, Messwerte, Beispiele und Bibliotheksdokumentation |
| CodeRoom Studio, Portal und Legacy | Visual Studio 2026 · TFS · Copilot · CodeRoom-Solution | Browserlaufzeit, Modulbereitstellung, Free Projects, DataLab und WebMCP |

Jeder Auftrag nennt AP, Analyseort, Ausführungsort, IDE, Versionsverwaltung, Assistent und Modus. Bei zwei Arbeitsbereichen gibt es getrennte Aufträge mit einem konkreten Übergabeergebnis. Änderungen in Portal oder Legacy erfolgen nur bei nachgewiesenem Bedarf.

## Arbeitspakete

| AP | Ergebnis | Federführung | Stand |
|---|---|---|---|
| 00 | ExperimentSeries startet Versuche korrekt | Cline | Abgeschlossen laut Projektstand |
| 01 | AgentEnvironment mit Beobachtungen und Aktionen | Cline | Analyse als Nächstes |
| 02 | Kontrollierte Ausführung und Schnellvorlauf | Cline | Geplant |
| 03 | Ziele, Bewertung und Abbruchbedingungen | Cline | Geplant |
| 04 | AgentTrace für nachvollziehbare Entscheidungen | Cline | Geplant |
| 05 | Vergleich von Strategien mit Versuchsreihen | Cline | Geplant |
| 06 | Beispiele, Dokumentation und Abnahme im Browser | Cline und Copilot in getrennten Aufträgen | Geplant |

### AP 00 · ExperimentSeries – abgeschlossen

Der Fehler in ExperimentSeries._prepare_trial() betraf das Reset-Ziel beim Versuchswechsel. Reset und die zugehörige interne Markierung gehören zur Simulation. Der Projektleiter hat AP 00 abgeschlossen. Kein erneuter Arbeitsauftrag.

### AP 01 · AgentEnvironment

**01.01 · Analyse · frameCraft Library · VS Code · Git · Cline · PLAN**

Am aktuellen Git-Stand von frameCraftSim.py prüfen, wie Simulation.reset(), action(), measure(), single_step(), update() und ExperimentSeries zusammenspielen. Ermitteln, welche Zustände der Agent lesen darf, wann eine Aktion wirksam wird und wer den nächsten Simulationsschritt auslöst. Insbesondere beachten, dass single_step() die Simulation pausiert und sync() aufruft.

**Ergebnis der Analyse** ist ein kurzer API-Vorschlag mit echten Funktionsnamen, einem Traffic-Ablauf und den offenen Entscheidungen. Das optionale Modul frameCraftAgent.py ist der bevorzugte Kandidat. Vor der Implementierung wird die Schnittstelle im Projektchat festgelegt.

**01.02 · Umsetzung nach Entscheidung · frameCraft Library · VS Code · Git · Cline · ACT**

Eine Umgebung kapselt die vorhandene Simulation. Das Lab legt sichtbare Beobachtungen, zulässige Aktionen und Metriken fest. Die Umgebung liefert einfache, vom Modell getrennte Daten zurück. Agenten erhalten keine veränderbaren Referenzen auf die Simulationswelt. Keine Abhängigkeit von einem KI-Anbieter, WebMCP oder Studio. Bestehende Projekte benötigen keinen neuen Import.

**Abnahme** · Eine lokale Strategie kann beobachten, eine erlaubte Aktion ausführen und die Wirkung nach einem definierten Schritt ablesen. Eine ungültige Aktion verändert die Simulation nicht.

**01.S · Integrationsanalyse nach 01.01 · CodeRoom Studio · Visual Studio 2026 · TFS · Copilot · nur lesen**

Anhand des API-Vorschlags prüfen, wie optionale Python-Module in Skulpt und ZIP-Export bereitgestellt werden. Vorhandene WebMCP-Werkzeuge für Parameter, Start, Stop und Messdaten sowie den Weg ins DataLab erfassen. Feststellen, ob ein laufendes Projekt zwischen Entscheidungen kontrolliert pausieren und Daten austauschen kann. Für Smart Home und Traffic getrennt angeben, was bereits funktioniert und was fehlt. Keine Umsetzung. Das Ergebnis bestimmt den Umfang von 06.02.

### AP 02 · Kontrollierte Ausführung und Fast-Forward

**Ort** · frameCraft Library · VS Code · Git · Cline

- **02.01** Eine Entscheidung für eine festgelegte Anzahl von Simulationstakten anwenden. Einzelbetrieb und Schnellvorlauf verwenden dieselben fachlichen Schritte. Timer, Ereignisse und Messungen bleiben aktiv.
- **02.02** Mehrere Schritte ohne Zeichnen ausführen. Tick-Grenze, vorzeitiges Ende und Abbruch berücksichtigen. Im Browser bleibt die Kontrolle nach begrenzten Blöcken beim Host.
- **02.03** Seed, Startparameter und Schrittzahl für reproduzierbare Läufe erfassen. Vorhandene Zufallsfunktionen nutzen.

**Abnahme** · Gleicher Seed, gleiche Parameter und gleiche Aktionen liefern innerhalb derselben Laufzeit im Einzelbetrieb und Schnellvorlauf dieselben fachlichen Messwerte. Ein Abbruch beendet den Lauf an der vorgesehenen Grenze.

### AP 03 · Ziele und Bewertung

**Ort** · frameCraft Library · VS Code · Git · Cline

- **03.01** Das Lab definiert Ziel, Kennzahlen, Einheiten und Bewertungsrichtung. Fachliche Messwerte bleiben neben einer optionalen Gesamtbewertung sichtbar.
- **03.02** Ziel erreicht, fachlicher Fehlschlag, Zeitlimit und manueller Abbruch bleiben unterscheidbar. Bestehende Auswertung über until und evaluate berücksichtigen.

**Abnahme** · Bei Traffic sind mittlere Wartezeit und längste Wartezeit getrennt auswertbar. Ein Lauf am Zeitlimit wird nur bei erfülltem Ziel als Erfolg gewertet.

### AP 04 · AgentTrace und Transparenz

**Ort** · frameCraft Library · VS Code · Git · Cline

- **04.01** Auf Wunsch pro Entscheidung Takt, Beobachtung, Aktion, Folgemesswerte und Ergebnis erfassen. Eine Strategie kann eine kurze fachliche Begründung liefern, etwa „Zufahrt Nord wartet am längsten“.
- **04.02** Aufzeichnung begrenzen, Kürzungen kenntlich machen und Daten in einfacher serialisierbarer Form bereitstellen. Keine zusätzliche Historie bei deaktivierter Aufzeichnung.

**Abnahme** · Eine Entscheidung lässt sich vom Sensorwert bis zur Wirkung nachvollziehen. Spätere Änderungen am Modell verändern frühere Einträge nicht.

### AP 05 · Agentenvergleich und Versuchsreihen

**Ort** · frameCraft Library · VS Code · Git · Cline

- **05.01** ExperimentSeries für wiederholte Läufe, Parameterreihen und Auswertung wiederverwenden. Zwischen Läufen auch den Zustand der Strategie zurücksetzen.
- **05.02** Jede Strategie mit derselben Seed-Liste, denselben Ausgangsparametern und demselben Zeitbudget vergleichen. Ergebnisse nach Strategie und Seed sowie zusammengefasst ausgeben. Abgebrochene Läufe separat ausweisen.

**Abnahme** · Feste und adaptive Ampelsteuerung laufen mit je zwei identischen Startfällen. Alle vier Ergebnisse sind eindeutig zuordenbar. Der Vergleich bleibt auch aussagekräftig, wenn die adaptive Steuerung schlechter abschneidet.

### AP 06 · KI-Labs, Dokumentation und Browserabnahme

**06.01 · frameCraft Library · VS Code · Git · Cline**

Zwei kleine Referenzbeispiele für Smart Home und Traffic erstellen. Vorhandene Modelle soweit geeignet wiederverwenden. Die öffentliche API mit einem minimalen Ablauf, Einheiten, gültigen Aktionen, Grenzen und Rückgabedaten dokumentieren. Eine kurze maschinenlesbare Lab-Beschreibung für die angedockte KI vorsehen, soweit der in 01.S ermittelte Datenweg sie nutzen kann.

**06.02 · CodeRoom Studio · Visual Studio 2026 · TFS · Copilot**

Nur die in 01.S belegten Integrationslücken schließen. Modulbereitstellung und Export prüfen, Beispiele als Python-2-Free-Projects bereitstellen und die vorhandenen WebMCP- und DataLab-Wege nutzen. Für Traffic bleibt die zeitkritische Steuerung lokal. Externe Entscheidungen nur an ausdrücklich unterstützten Haltepunkten zulassen. Fehlende Fähigkeiten im Abnahmebericht benennen.

**06.03 · Gemeinsame manuelle Abnahme · CodeRoom Studio im Browser · Projektleitung**

1. Smart Home mit zwei Heizstrategien ausführen. Die angedockte KI soll über WebMCP die Versuche anstoßen, Messwerte lesen und ihre Empfehlung mit Verbrauch und Komfort begründen.
2. Traffic mit fester und adaptiver Steuerung unter gleichen Bedingungen starten. In den Messwerten den Unterschied erkennen und eine Entscheidung anhand des Trace erklären.
3. Ein bestehendes Projekt ohne Agentenfunktionen unverändert starten.

## Arbeitsweise und Umfang

- Python-2-/Skulpt-Kompatibilität bewahren. Keine neuen zwingenden Laufzeitabhängigkeiten.
- Pro kleiner Änderung ein bis zwei gezielte Prüfungen. Gemeinsame manuelle Abnahme am Ende. Keine zusätzlichen Test- oder Refactoringpakete.
- Automatische WebMCP-Tool-Generierung, vollständiges Speichern und Wiederherstellen von Simulationszuständen, Replay, parallele Vergleichsansicht und Gymnasium-Kompatibilität bleiben außerhalb von 1.3.
- Die vorgeschlagenen Schnittstellennamen sind bis zur Analyse vorläufig. Der Plan beschreibt geplante Funktionen und keine bereits nachgewiesenen Fähigkeiten des Browsers.

---

## Startprompt für AP 01.01

```text
AP 01.01 – AgentEnvironment für frameCraft 1.3 KI-Labs
Analyseort und Ausführungsort ausschließlich frameCraft Library,
Repository pygame-framecraft, VS Code, Git, Cline.
Modus PLAN. Nur lesen. Keine Änderungen, Tests oder Installationen.

AP 00 ist abgeschlossen. Untersuche am aktuellen Git-Stand die kleinste
geeignete Schnittstelle für eine optionale AgentEnvironment in
frameCraftAgent.py. Nutze frameCraftSim.py und nur direkt relevante
Abhängigkeiten. Keine erneute allgemeine Bestandsaufnahme.

1. Zeige anhand der tatsächlichen Methoden, wie reset, Seed, action,
   measure, single_step, update und ExperimentSeries zusammenspielen.
   Kläre insbesondere Pause, sync, Tick-Verantwortung und Messzeitpunkt.
2. Schlage eine minimale öffentliche API für sichtbare Beobachtungen,
   erlaubte Aktionen, Zustand und Metriken vor. Zeige, wie sich ungültige
   Aktionen vor einer Zustandsänderung zurückweisen lassen.
3. Zeige einen kurzen Traffic-Ablauf als Pseudocode. Der Agent liest
   Warteschlangen, wählt eine erlaubte Aktion und sieht nach einem
   definierten Schritt die Wirkung. Erkläre kurz, was Smart Home für
   reine Parameterexperimente bereits mit ExperimentSeries erledigen kann.
4. Prüfe Python-2-/Skulpt-Verträglichkeit und ob der Kern ohne Fenster,
   pygame-Initialisierung, CodeRoom, WebMCP und KI-Dienst nutzbar ist.
   Nenne konkrete Abhängigkeiten und nötige Übergabepunkte an Studio.
   Die CodeRoom-Solution wird getrennt in Visual Studio 2026 analysiert.

Liefere eine kurze Tabelle mit Datei, Funktion und Befund, den API-Vorschlag,
den Beispielablauf und nur die tatsächlich offenen Architekturentscheidungen.
Keine Implementierung. Danach anhalten.
```

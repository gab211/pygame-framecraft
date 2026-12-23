# Entwicklungsstand

| AP | Stand | Nachweis |
|---|---|---|
| 01.01 | Umgesetzt | Layout-Streifen, Paddingbegrenzung, Prozentwerte und Hochformatabfrage; Abnahme bestanden |
| 01.02 | Umgesetzt | Row, Column und zeilenweises Grid mit begrenzten Gaps und Restpixelverteilung; Abnahme bestanden |
| 01.03 | Umgesetzt | Inset und neun Anchor-Ausrichtungen; gezielte Tests bestanden |
| 01.04 | Umgesetzt | Gewichtete Aufteilung und Wrap einschließlich Höhenprüfung; gezielte Tests bestanden |
| 01.05 | Umgesetzt | Seitenverhältnisgetreuer Viewport, Transformationen und halb offene contains-Grenzen; Abnahme und Round-trip-Test bestanden |
| 01.06 | Umgesetzt | UI_TEXT-Styles mergen Bestand → Theme → Widget → Zustand in einem lokalen Dictionary; gezielte Tests bestanden |
| 01.07 | Umgesetzt | Normal, Hover, Pressed, Selected und Disabled mit Vorrang Disabled > Pressed > Hover > Selected > Normal; gezielte Tests bestanden |
| 01.08 | Umgesetzt | Optionale Box-Effekte, begrenzte Zeichenarbeit und größen-/stilabhängiger Cache; displayfreie Tests bestanden |
| 01.09 | Umgesetzt | Optionale halbtransparente UI-Boxhintergründe mit deckendem Fallback; gezielte Tests 14/14 bestanden |
| 01.10 | Umgesetzt | Optionale RGB-Farbtransition mit `transition_duration` und vorhandenem `ctx.dt`; gezielte Tests bestanden |
| 01.11 | Umgesetzt | Dunkles/helles Preset und registrierbare Themes; lokale Overrides und Szenenbereinigung gezielt getestet |
| 01.12 | Umgesetzt | Panel, Metric, Status und Legend auf GFX/UI_TEXT komponiert; gezielte Tests bestanden |
| 01.13 | Umgesetzt | Gemeinsame nullinklusive BarAxis-Skala und signierte ProgressBars; gezielte Tests bestanden |
| 01.14 | Umgesetzt | Layout-Rechtecke für VBUTTON, getrennte Sichtbarkeit/Sperre und Tastaturaktion-Suppression; gezielte Tests bestanden |
| 01.15 | Implementiert; visuell offen | Adaptive Braking-/Casino-Kopien für fünf Referenzauflösungen; displayfreie Geometrie- und Simulationsregression bestanden |
| 01.16 | Teilweise umgesetzt | UI-Text-/Style- und Dashboard-Generierungsvertrag in `docs/api/ui.md` ergänzt; Minimalbeispiel und weitere unabhängige Teile noch offen |
| 02 | Anforderungen erfasst | Host und Exporter separat prüfen |

Nach dem Lauf je AP Ergebnis, geänderte Dateien, Testbefehl und offene Punkte eintragen. Fehlende Laufzeit als ungeprüft kennzeichnen.

| Prüfung | Stand |
|---|---|
| CPython 3.14, Geometrie | bestanden: `python docs/development/framecraft/check_layout.py src` (4/4); `python tests/test_adaptive_layout.py` (7/7); `python -m py_compile src/frameCraftUI.py tests/test_adaptive_layout.py examples/adaptive_layout/main.py` erfolgreich |
| AP 01.06, Style-Merge | bestanden: `python tests/test_adaptive_layout.py` (9/9); Syntaxprüfung siehe unten |
| AP 01.07, Textzustände | bestanden: `python tests/test_adaptive_layout.py` (11/11); `python -m py_compile src/frameCraftUI.py tests/test_adaptive_layout.py` erfolgreich |
| AP 01.08, UI-Effekte | displayfreie Konfiguration/Cache-Prüfung; Renderer ungeprüft (pygame fehlt) |
| Standard-pygame, Beispiel | ungeprüft: pygame ist in der Umgebung nicht verfügbar; daher keine Bildschirmprüfung |
| AP 01.15, Braking Lab/Casino Lab | displayfrei bestanden: fünf Auflösungen und Button-Geometrie getestet; Renderer/visuelle Abnahme ausstehend |
| Legacy, Skulpt | ungeprüft; außerhalb dieses Auftrags |
| Studio, Skulpt | ungeprüft; außerhalb dieses Auftrags |
| ZIP-Export | ungeprüft; außerhalb dieses Auftrags |

## AP 01.01–01.05 Abschluss

- Geänderte/neu erstellte Dateien: `src/frameCraftUI.py`, `tests/test_adaptive_layout.py`, `examples/adaptive_layout/main.py`.
- Die mitgelieferte Abnahme `check_layout.py` blieb unverändert. Sie lief mit 4/4 bestandenen Tests.
- Der gezielte Zusatztest lief mit 7/7 bestandenen Tests; Syntaxprüfung aller drei Python-Dateien war erfolgreich.
- `python -m unittest discover -s tests -v` ist in dieser Umgebung nicht vollständig ausführbar: bestehende `test_physics.py` und `test_simulation.py` benötigen `pytest`, das unter Python 3.14 nicht installiert ist. Keine Installation vorgenommen.
- Das Beispiel nutzt vorhandene GFX-Primitive und UI_TEXT. Querformat ist als Standard (960 × 600) gesetzt; für Hochformat WIDTH/HEIGHT auf 600/800 ändern. Bildschirmdarstellung nicht geprüft, da pygame fehlt.
- Keine Änderungen an Engine, Renderer, Host, Export oder bestehenden Beispielen; kein Commit/Push.
- Nächster Abnahmeschritt: `python -m pip install -e ".[test]"`, danach `python -m pytest` und das Beispiel unter Standard-pygame in Quer- und Hochformat visuell prüfen. Legacy/Studio-Skulpt und ZIP-Export gehören nicht zu diesem AP.

## AP 01.06 Abschluss

- Geänderte Dateien für dieses AP: `src/frameCraftUI.py`, `tests/test_adaptive_layout.py`, `docs/development/framecraft/STATUS.md`.
- `UI_THEME` speichert eine Kopie des Theme-Dictionaries; `UI_TEXT` akzeptiert optionale `style`- und `state`-Dictionaries. `_text_style` erzeugt pro Aufruf ein neues Ergebnis und merged Bestand → Theme → Widget → Zustand. Ohne Style-Opt-in bleiben bestehende Standardwerte erhalten.
- Prüfung: `python tests/test_adaptive_layout.py` (9/9 bestanden); `python -m py_compile src/frameCraftUI.py tests/test_adaptive_layout.py` erfolgreich.
- Renderer-/Bildschirmdarstellung, Standard-pygame, Legacy und Studio/Skulpt bleiben ungeprüft; dieses AP prüft ausschließlich die displayfreie Merge-Logik. Vorhandene umfassende pytest-Suite nicht erneut ausgeführt (pytest in der Umgebung nicht verfügbar, laut vorherigem Status).
- Offene Punkte: AP 01.07–01.11 einschließlich Zustandsprioritäten und Rendererintegration sind nicht Teil dieses Arbeitspakets.

## AP 01.07 Abschluss

- `UI_TEXT` unterstützt optionale Zustands-Styles (`states`) und explizite Flags `hovered`, `pressed`, `selected` und `disabled`. Zustand wird pro Draw-Aufruf aufgelöst; Disabled hat Vorrang, danach Pressed vor Hover. Selected bleibt aktiv, bis der Aufrufer es ändert.
- Touch/Host-Eingabe benötigt keine Hover-Erkennung: ohne `hovered=True` wird kein Hover-Zustand angenommen. Der Aufrufer setzt Zustandsflags; es wurde keine neue Eingabepolling- oder Event-Infrastruktur ergänzt.
- Zustands-Dictionaries werden kopiert, unzulässige Zustandsnamen/-werte abgelehnt und Styles nicht global mutiert. Die vorhandene AP-01.06-Option `state` bleibt als expliziter letzter Override erhalten.
- Prüfung: `python tests/test_adaptive_layout.py` (11/11 bestanden); `python -m py_compile src/frameCraftUI.py tests/test_adaptive_layout.py` erfolgreich.
- Renderer mit echtem pygame, Skulpt/Touch-Host und visuelle Prioritätsdarstellung ungeprüft; pygame ist in der Umgebung nicht verfügbar. AP 01.08–01.11 bleiben offen.

## AP 01.08 Abschluss

- `UI_TEXT(style=...)` unterstützt einzeln optionale `radius`, `shadow`, `bevel`, `inset`, `gradient_h`, `gradient_v` und `glow`. Ohne diese Keys bleibt der bisherige Renderpfad erhalten.
- Verläufe sind auf höchstens 32 Streifen je Box begrenzt; Radius auf 64 Pixel sowie halbe Boxausdehnungen. Glow zeichnet höchstens drei Konturen. Effektflächen werden nach Größe und Effektstil gecacht; der Cache ist auf 48 Einträge begrenzt und wird bei Erreichen der Grenze verworfen.
- Prüfung: displayfreie Tests für Opt-in und Cache-Signatur (Größe/Stil) sowie vorhandene Adaptive-UI-Tests; Render-/Pixelverhalten nicht geprüft.
- Standard-pygame/pygame-light und Skulpt ungeprüft (pygame nicht verfügbar). AP 01.09–01.11 bleiben offen.

## AP 01.09 Abschluss

- `UI_TEXT(style={"bg": (r, g, b), "bg_alpha": 0..255})` unterstützt optionale Transparenz der Boxfläche. Alternativ kann `bg` RGBA enthalten; dessen vierter Kanal überschreibt `bg_alpha`. Bestehende RGB-Hintergründe bleiben deckend. Textoberfläche und Textalpha bleiben separat, damit Boxtransparenz die Textlesbarkeit nicht verändert.
- Effektflächen werden mit `pygame.SRCALPHA` angelegt und nur bei bestätigtem SRCALPHA-Oberflächenflag als transparent gerendert. Ohne diese Rendererfunktion bleibt die Box deckend; vorhandene Textdarstellung bleibt unabhängig davon erhalten. Alpha-Wert fließt in die Effekt-Cache-Signatur ein.
- Geänderte Dateien für dieses AP: `src/frameCraftUI.py`, `tests/test_adaptive_layout.py`, `docs/development/framecraft/STATUS.md`. Bereits vor AP 01.09 vorhandene Nutzeränderungen in `src/frameCraftUI.py` und nicht verfolgte Dateien wurden erhalten.
- Prüfung: `python tests/test_adaptive_layout.py` (14/14 bestanden); `python docs/development/framecraft/check_layout.py src` (4/4 bestanden); `python -m py_compile src/frameCraftUI.py tests/test_adaptive_layout.py` erfolgreich.
- Echter Pixelverbund über zweifarbigem Hintergrund, Standard-pygame, pygame-light und Skulpt ungeprüft, da pygame-kompatibler Renderer hier nicht verfügbar ist. AP 01.10–01.11 waren zum Abschluss von AP 01.09 noch offen.

## AP 01.10 Abschluss

- `UI_TEXT(..., style={"transition_duration": seconds})` aktiviert eine optionale RGB-Farbtransition. Sie interpoliert die jeweils aufgelöste Textfarbe einschließlich Zustands-Styles; bei einem neuen Ziel beginnt sie von der aktuell dargestellten Farbe.
- `UI_DRAW(screen, ctx, dt=None)` akzeptiert optional `dt`; bei ausgelassenem Argument wird rückwärtskompatibel `ctx.dt` verwendet. Ohne positives `transition_duration` bleibt die Darstellung unverändert; Dauer null schaltet sofort um. Negative, fehlerhafte oder nichtnumerische Dauern werden wie null behandelt.
- Geänderte Dateien für dieses AP: `src/frameCraftUI.py`, `tests/test_adaptive_layout.py`, `docs/api/ui.md`, `docs/development/framecraft/STATUS.md`. Vorhandene Nutzeränderungen blieben erhalten.
- Prüfung AP 01.13: `python tests/test_adaptive_layout.py` (22/22), `python docs/development/framecraft/check_layout.py src` (4/4), `python -m py_compile src/frameCraftUI.py tests/test_adaptive_layout.py` und `git diff --check` erfolgreich.
- Renderer-/Pixelverhalten mit Standard-pygame, pygame-light und Skulpt ungeprüft; pygame-kompatibler Renderer ist in der Umgebung nicht verfügbar. AP 01.11 bleibt offen.

## AP 01.11 Abschluss

- `UI_THEME_PRESET("dark"/"light")` wählt eingebaute Themes; `UI_THEME_REGISTER(name, style)` registriert ein eigenes, kopiertes Theme. Die vorhandene `UI_THEME(style)`-API zum Setzen/Lesen des aktiven Dictionaries bleibt rückwärtskompatibel.
- Theme-Styles werden zur Auflösung mit Bestand → Theme → Widget → Zustand → explizitem Zustand gemerged. Lokale Styles bleiben erhalten; Themewechsel ändern keine gespeicherten Widget-Dictionaries. `UI_THEME({})` setzt auf den neutralen Zustand zurück.
- Das adaptive Layout-Beispiel zeigt beide Varianten durch die Konstante `THEME`; der Szenenaufbau leert zuerst UI-Registrierungen und stellt den globalen Theme-Zustand anschließend zurück.
- Geänderte Dateien für dieses AP: `src/frameCraftUI.py`, `tests/test_adaptive_layout.py`, `examples/adaptive_layout/main.py`, `docs/api/ui.md`, `docs/development/framecraft/STATUS.md`. Bereits vorhandene Änderungen der Arbeitskopie wurden nicht verworfen.
- Prüfung: `python tests/test_adaptive_layout.py`, `python docs/development/framecraft/check_layout.py src` und `python -m py_compile src/frameCraftUI.py tests/test_adaptive_layout.py examples/adaptive_layout/main.py`.
- Visuelle Rendererprüfung mit Standard-pygame/pygame-light sowie Legacy-/Studio-Skulpt ungeprüft (pygame-kompatibler Renderer in dieser Umgebung nicht verfügbar). Keine Installation vorgenommen.

## AP 01.12 Abschluss

- `Panel`, `Metric`, `Status` und `Legend` komponieren vorhandene GFX-Rechtecke und `UI_TEXT`-Registrierungen/Bindings. Die APIs registrieren keine Buttons oder Trefferflächen; GFX-Hintergründe bleiben getrennt von UI-Text und können daher vorhandene Bedienelemente nicht als Klickfläche beanspruchen.
- Panel- und Legend-GFX werden beim Aufbau ersetzt, nicht bei wiederholtem Aufbau angehängt. Maße und Legendeneinträge werden validiert. Alle Implementierungen verwenden Python-2-taugliche Syntax und vorhandene Module/APIs.
- Geänderte Dateien für dieses AP: `src/frameCraftUI.py`, `tests/test_adaptive_layout.py`, `docs/api/ui.md`, `docs/development/framecraft/STATUS.md`.
- Prüfung: `python tests/test_adaptive_layout.py`, `python docs/development/framecraft/check_layout.py src` und `python -m py_compile src/frameCraftUI.py tests/test_adaptive_layout.py`.
- Echte Renderer-Reihenfolge gegenüber VBUTTON, Bildschirmdarstellung, Standard-pygame/pygame-light und Legacy-/Studio-Skulpt ungeprüft (pygame-kompatibler Renderer in dieser Umgebung nicht verfügbar). AP 01.13–01.16 bleiben offen.

## AP 01.13 Abschluss

- `BarAxis(minimum, maximum, unit="")` stellt eine gemeinsame numerische Skala bereit, erweitert die Grenzen nötigenfalls bis Null und vermeidet eine degenerierte Nullbreite durch den Fallback `[-1, 1]`. Werte außerhalb des Bereichs werden bei der Koordinatenabbildung begrenzt.
- `ProgressBar(name, rect, entity, value, axis, style=None, z=0)` komponiert vorhandene GFX-Rechtecke. Negative Werte füllen ab Null nach links, positive nach rechts. Soll- und Ist-Balken verwenden dieselbe Axis-Instanz; `unit` bleibt bewusst Metadatum und wird nicht automatisch dargestellt. Keine Trefferflächen oder neue Renderer-/Eingabelogik.
- Geänderte Dateien für dieses AP: `src/frameCraftUI.py`, `tests/test_adaptive_layout.py`, `docs/api/ui.md`, `docs/development/framecraft/STATUS.md`. Vorhandene Änderungen der Arbeitskopie wurden erhalten.
- Prüfung: `python tests/test_adaptive_layout.py` (22/22), `python docs/development/framecraft/check_layout.py src` (4/4), `python -m py_compile src/frameCraftUI.py tests/test_adaptive_layout.py` und `git diff --check` erfolgreich.
- Echte Darstellung mit Standard-pygame/pygame-light sowie Legacy-/Studio-Skulpt ungeprüft: pygame-kompatibler Renderer ist in der Umgebung nicht verfügbar. AP 01.14–01.16 bleiben offen.

## AP 01.14 Abschluss

- `frameCraft.VBUTTON` verwendet das übergebene Pixelrechteck unverändert für Renderer und Trefferprüfung; Rechtecke aus den Layout-APIs lassen sich direkt weiterreichen. Bestehende Signatur und Standarddarstellung bleiben erhalten.
- `VBUTTON_SHOW` steuert weiterhin nur Sichtbarkeit/Pointerinteraktion. Neu ist `VBUTTON_ENABLE`, das unabhängig davon die Aktionsannahme sperrt. Bei deaktiviertem Button wird dessen Aktion auch bei gemeinsamem Tastatur-BIND unterdrückt; bei bloß unsichtbarem Button bleibt die Tastaturaktion nutzbar.
- Buttons werden im bestehenden Szenenaufbau registriert; Reset leert die Registrierung vor dem Szenenaufbau. Kein zusätzlicher automatischer Registrierungs- oder Rendererpfad.
- Geänderte Dateien für dieses AP: `src/frameCraft.py`, `tests/test_vbutton_rendering.py`, `docs/api/ui.md`, `docs/ai/engine-contract.md`, `docs/development/framecraft/STATUS.md`. Vorhandene Änderungen außerhalb des AP blieben erhalten.
- Prüfung: `python -m py_compile src/frameCraft.py tests/test_vbutton_rendering.py` und `git diff --check` erfolgreich. Displayfreier Fake-Pygame-Smoke-Test für Layout-Rechteck, Tastatur trotz Unsichtbarkeit, Sperre/geteilte Aktion, erneutes Aktivieren und Reset/Neuaufbau erfolgreich (6 Assertion-Gruppen).
- `python -m pytest -q tests/test_vbutton_rendering.py` ungeprüft/nicht ausführbar: pytest ist nicht installiert. Keine Installation vorgenommen. Der pytest-Testcode wurde daher nicht ausgeführt.
- Bildschirmdarstellung, Standard-pygame, pygame-light sowie Legacy-/Studio-Skulpt ungeprüft, sofern keine passende Laufzeit verfügbar ist.

## AP 01.15 Abschluss

- Separate adaptive Kopien erstellt: `examples/braking_lab/adaptive.py` und `examples/casino_lab/adaptive.py`. Die vorhandenen `main.py`-Originale sind unverändert.
- Beide Varianten berechnen ein responsives Layout aus der Canvas-Größe und unterstützen 1920×1080, 1366×768, 1024×768, 768×1024 und 390×844 mit jeweils einer gemeinsamen Implementierung. Verwendet werden vorhandene `Layout`, `Wrap`, `Viewport`- und VBUTTON-APIs; Kontrollbeschriftungen sind auf kleinen Flächen gekürzt.
- Bestehende Braking-Physik, Einstellungen, Reset/Pause/Start sowie Casino-Experimente, Zufallsmodell, Batch/Auto/Seed/Reset und Tastaturbindungen bleiben in den Kopien erhalten. Buttons werden einmal beim Szenenaufbau erzeugt.
- Geänderte Dateien für dieses AP: die zwei adaptiven Beispiele, `tests/test_adaptive_layout.py` und diese Statusdatei. Keine Engine-/Rendereränderungen und keine Installationen.
- Displayfreie Prüfung: `python tests/test_adaptive_layout.py` (26/26), `python docs/development/framecraft/check_layout.py src` (4/4) sowie `python -m py_compile examples/braking_lab/adaptive.py examples/casino_lab/adaptive.py tests/test_adaptive_layout.py` erfolgreich. Die Tests decken fünf Auflösungen, Button-Geometrie, Viewport-Abbildung und GFX-Anker ab. Originale per `git diff --exit-code` geprüft; `git diff --check` sauber.
- Visuelle Abnahme mit Standard-pygame, Legacy/Studio und tatsächliche Maus-/Touch-Interaktion bleibt ausstehend, da die erforderlichen Renderer/Hosts in der Umgebung nicht verfügbar sind. Die vorhandenen Layout- und Simulationslogiktests ersetzen diese Abnahme nicht. Keine Screenshots erstellt.

## AP 01.16 (Teilauftrag)

- Öffentliche UI-Text-, Theme-, Dashboard- und Bar-Signaturen, unterstützte Style-Keys und dokumentierte Grenzen ergänzt; bestehende API-Beispiele beibehalten.
- Geändert: `docs/api/ui.md`, `docs/development/framecraft/STATUS.md`.
- Minimalbeispiel sowie weitere unabhängige Teile von AP 01.16 nicht umgesetzt.

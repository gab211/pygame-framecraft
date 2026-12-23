# Adaptive UI & Styling | Spezifikation 1

## Block A | Verbindliche Ziel-API für den ersten Auftrag

Alle Namen liegen in frameCraftUI.py. Geometrie funktioniert ohne Display und ohne pygame. Die logische Canvas-Größe stammt aus dem Projekt. Host-Skalierung verändert diese Geometrie nicht. Eine neue logische Größe erfordert neue Berechnung aus den ursprünglichen Eingaben. Keine automatische Browsererkennung.

### 01.01 | Layout

- Layout(width, height, padding=0) stellt width, height und remaining() bereit. Padding gilt gleichmäßig innen. Rechtecke sind Tupel (x, y, w, h) in ganzen Pixeln, Ursprung oben links. Breite und Höhe dürfen null werden.
- top(size), bottom(size), left(size), right(size) geben einen Streifen zurück und verkleinern die Restfläche. remaining() liest sie ohne Verbrauch. Prozentangaben wie "25%" beziehen sich auf die aktuelle Restachse und werden abgerundet. Ganze Zahlen sind Pixel. Übergröße auf die verfügbare Länge begrenzen. Zu großes Padding pro Achse auf die halbe Länge abrunden und begrenzen.
- Negative Maße, fehlerhafte Prozentangaben oder Prozente außerhalb 0–100 mit ValueError ablehnen. Keine stillen Fallbacks bei ungültigen Werten.

### 01.02 | Raster

- Row(rect, count, gap=0, weights=None) und Column(rect, count, gap=0, weights=None) geben Listen von Rechtecken zurück. Grid(rect, cols, rows, gap=0) liefert eine flache Liste zeilenweise von oben links.
- Positive ganzzahlige Anzahlen. Gap ist ein nichtnegativer ganzzahliger Abstand nur zwischen Feldern. Pro Achse auf Länge // (Anzahl - 1) begrenzen, bei einem Feld null. Erst Abstände abziehen, dann gleichmäßig teilen. Restpixel von links bzw. oben zuweisen. Kein Überlauf bei winzigen Flächen.

### 01.03 | Verschachtelung

- Inset(rect, padding) wendet die Paddingregel auf beliebige Zellen an. Anchor(rect, width, height, anchor="center") begrenzt die Zielgröße auf die Zelle und richtet sie aus. Gleiche neun Namen wie UI_TEXT von topleft bis bottomright. Mittig mit abgerundeter halber Restlänge. Unbekannte Anker lösen ValueError aus.
- Alle Rückgaben können unmittelbar in weitere Layoutfunktionen oder als VBUTTON-Rechteck eingehen. Keine automatische Registrierung von Buttons oder Texten.

### 01.04 | Flexible Aufteilung und Umbruch

- weights ist eine Liste positiver ganzzahliger Gewichte passend zu count. Anteile einzeln abrunden, Restpixel in Reihenfolge verteilen. Keine Abhängigkeit von Dictionary-Reihenfolgen.
- Wrap(rect, count, min_width, row_height, gap=0) verwendet so viele gleich breite Spalten wie möglich, höchstens count. Spaltenzahl mindestens eins, auch unterhalb min_width. Letzte Zeile linksbündig im selben Raster. Feste Zeilenhöhe. Bei unzureichender Höhe ValueError statt unsichtbarer oder überlappender Controls. min_width und row_height positiv. Bei count=0 leere Liste.
- Layout.is_portrait() ergibt height > width. Für Breakpoints reichen direkte Vergleiche mit layout.width. Keine zusätzliche Regelsprache.

### 01.05 | Viewport

- Viewport(rect, world) akzeptiert ein Pixelrechteck und ein Weltrechteck (x, y, Breite, Höhe) mit positiven Ausdehnungen. Weltursprung darf negativ sein. Beide Y-Achsen zeigen nach unten. Bei ungültigen Ausdehnungen ValueError.
- scale = min(float(w) / world_w, float(h) / world_h). Zentriere die Welt im verfügbaren Rechteck, behalte das Seitenverhältnis bei. content ist das tatsächlich belegte Rechteck als Float-Tupel.
- to_screen(x, y) und to_world(x, y) liefern Float-Paare ohne Rundung oder Begrenzung. contains(px, py) prüft content links und oben einschließlich, rechts und unten ausschließlich. Positionen im Randbereich vor Interaktionen mit contains filtern. Keine physikalischen Zustandsänderungen, kein Kamera-Follow, kein grafisches Clipping.

### Referenz für das Beispiel

```python
layout = ui.Layout(W, H, padding=8)
header = layout.top(28)
controls = layout.bottom(32)
portrait = layout.is_portrait()
cards = ui.Grid(layout.top(80 if portrait else 40),
                2 if portrait else 4, 2 if portrait else 1, gap=4)
view = ui.Viewport(ui.Inset(layout.remaining(), 4), (-10, -5, 20, 10))
```

Ein unabhängiges Beispiel unter examples/adaptive_layout/main.py mit 960 × 600 und 600 × 800 über leicht änderbare Konstanten. Flächen, vier kurze Messwerte, Weltmittelpunkt und Bedienelemente zeigen. Bestehende UI_TEXT-Anker nutzen, Beschriftungen auch bei 320 × 200 kurz halten. Buttons nur beim Szenenaufbau erzeugen. Das Beispiel muss ohne DataLab laufen.

### Prüfung

Vom Repository-Stamm mit Python 3 ausführen, bei anderer Quellstruktur das Modulverzeichnis anpassen.

```text
python docs/development/framecraft/check_layout.py src
```

Zusätzlich gezielte Tests für ungültige Argumente, alle Anker, Prozentwerte und Umbruch ergänzen. Das mitgelieferte Skript prüft den öffentlichen Vertrag ohne Display. Eine Bildschirmprüfung bleibt separat.

## Block B | Folgeaufträge, noch nicht zur Implementierung freigegeben

| AP | Ziel | Abnahmekriterium |
|---|---|---|
| 01.06 | Lokale Style-Dictionaries mit Reihenfolge Bestand, Theme, Widget, Zustand | Keine Mutation gemeinsamer Dictionaries. Ohne Opt-in unveränderte Standarddarstellung |
| 01.07 | Normal, Hover, Pressed, Selected und Disabled | Disabled hat Vorrang, Pressed vor Hover. Auswahl bleibt nach Loslassen sichtbar. Touch braucht kein Hover |
| 01.08 | Radius, Schatten, Bevel, Inset, horizontaler und vertikaler Verlauf, Glow | Musterflächen mit einzeln abschaltbaren Effekten. Aufwendige Verläufe begrenzen, Cache bei Größen- und Stilwechsel aktualisieren |
| 01.09 | Transparenz nach Rendererprüfung | Halbdurchsichtige Fläche über zweifarbigem Hintergrund prüfen. Bei fehlender Unterstützung deckende Ersatzfarbe. Textlesbarkeit erhalten |
| 01.10 | Optionale einfache Farbtransition | Nur bei Umsetzung mit bestehendem dt und einer Dauerangabe. Dauer null schaltet sofort. Sonst zurückstellen |
| 01.11 | Mitgelieferte und eigene Themes | Dunkles und helles Beispiel. Lokale Überschreibung bleibt erhalten. Szenenwechsel hinterlässt keine ungewollten Styles |

## Block C | Integration

- 01.12 Panel, Metric, Status und Legend auf vorhandene GFX-Flächen und UI_TEXT-Bindings aufsetzen. Hintergründe unter Bedienelementen einordnen. UI_DRAW liegt im bisherigen Renderer über den Buttons. Keine verdeckten Klickflächen.
- 01.13 ProgressBar und BarAxis mit gemeinsamen Skalen und Einheiten. Nullbereich und negative Werte bewusst behandeln. Soll und Ist auf derselben Achse.
- 01.14 VBUTTON nutzt berechnete Rechtecke. Trefferfläche und Darstellung stimmen überein. Sichtbarkeit und Sperre getrennt behandeln. Für gemeinsam genutzte Tastaturaktionen prüft auch die Fachlogik die Sperre. Keine doppelten Registrierungen bei Reset.
- 01.15 Kopien von Braking Lab und Casino Lab in fünf Formaten testen. Bei Platzmangel Layout umstellen oder Details reduzieren. Lange deutsche Beschriftungen, Reset, Maus, Touch und Tastatur einbeziehen. Legacy und Studio mit verfügbaren Renderern sowie Standard-pygame getrennt protokollieren.
- 01.16 Generierungsvertrag erst mit geprüften öffentlichen Signaturen, unterstützten Styles, Grenzen und einem Minimalbeispiel ergänzen. Bestehende API-Beispiele behalten.

Für B und C vor der jeweiligen Implementierung öffentliche Signaturen und betroffene Module festlegen. Diese Abschnitte beschreiben den Funktionsumfang und die Abnahme.

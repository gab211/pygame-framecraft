# frameCraft | Entwicklungsroadmap

Ziel ist ein kurzer, portabler Python-Code für interaktive Experimente und spielbare Prototypen. Erfolg am Braking Lab und am Casino Lab prüfen. Jeweils die Zahl der manuell gesetzten Positionen, notwendige Eingabelogik und Verhalten bei Formatwechsel vor und nach dem Umbau einer Kopie vergleichen. Originale erhalten.

| Reihenfolge | Ergebnis | Abnahme |
|---|---|---|
| 01A | Layout und Viewport, AP 01.01–01.05 | Geometrie ohne Display testen, zwei Formate demonstrieren |
| 01B | Styles, Zustände, Effekte, Themes, AP 01.06–01.11 | Musteransicht mit und ohne Theme, Aufwand auf Zielgeräten prüfen |
| 01C | Dashboard und VBUTTON, AP 01.12–01.16 | Referenzlayouts, Klickflächen, Reset und bisherige Beispiele prüfen |
| 02 | Parameter Controls | Gleiche Startwerte und Sperrregeln in Legacy, Studio und ZIP |
| 03 | Performance nach UI und Parametern | Messungen mit identischen Szenen, erst dann optionalen JS-Pfad mit Python-Fallback auswählen |
| 04 | Prozedurale Grafik, Kamera und Animation | Kleiner spielbarer Prototyp ohne externe Assets mit Weltkoordinaten und ortsfestem HUD |
| 05 | Verhalten, Tilemaps und Navigation | Roboter folgt Wegpunkten, reagiert auf Hindernisse und setzt sauber zurück |
| 06 | Versuchsreihen und Telemetrie | Begrenzte Spuren, reproduzierbare Läufe und Soll-Ist-Vergleich |
| 07 | Szenenübergänge und Audio | Separat entscheiden, sobald Lebenszyklus und Host-Unterstützung geklärt sind |

Die Reihenfolge ab 03 ist ein Vorschlag. Nur 01A ist im Startauftrag enthalten. Nach jeder freigegebenen API die Signaturen, ein minimales Beispiel und bekannte Grenzen für die KI-Generierung dokumentieren.

## Block 02 | Anforderungen vormerken

1. Lokale Zahlenwerte an Objektattribute oder Dictionary-Einträge binden. Bei SimSpec die vorhandenen parameter_defs und set_parameter verwenden. Keine parallele Wertkopie. Schritt, Grenzen, Dezimalpräzision und Einheit berücksichtigen.
2. Laufparameter über VBUTTON und Tastatur mit derselben Aktion bedienen. Bei Sperre, Grenzwert ohne Änderung und gegensätzlichen Eingaben keine Änderung melden. Änderungen pro Frame bündeln. Der Aufrufer entscheidet über genau einen nötigen Reset. Kein automatischer Neuaufbau der Welt bei jedem Tastendruck.
3. DataLab ausschließlich für Konfiguration. Je Parameter genau eine führende Quelle. Controls einmal vor dem Start registrieren. Bestehende SimSpec-Werte für Welt und Körper erst beim vorgesehenen Reset übernehmen. Körperreferenzen anschließend neu beziehen.
4. Vor jeder Exportänderung vorhandene Wrapper im tatsächlichen Exporter prüfen. Fehlende Builtins einzeln ergänzen. slider und number übernehmen name, label, min, max, step, default. checkbox übernimmt name, label, default. dropdown übernimmt name, label, options, default. param(name, default) liefert den registrierten Wert oder bei unbekanntem Namen den Aufrufdefault. measure(name, value) darf ohne Host wirkungslos bleiben. Native Funktionen erhalten. Keine rekursiven Wrapper.
5. Tests mit fehlendem, teilweisem und vollständigem Host. Null, False und gültige Dropdown-Werte einschließlich des ersten Eintrags erhalten. Reset erhält ausgewählte Parameter. Exportiertes Projekt mit Standard-pygame starten. Legacy und Studio separat prüfen. Exporter und Browser-Host sind eigene Integrationsaufträge.

# Arbeitsregeln für frameCraft

Diese Regeln gelten für die hier beschriebenen Aufträge. Vorhandene Repository-Regeln mitlesen. Bestehende Nutzeränderungen erhalten. Nur die für den Auftrag nötigen Dateien anfassen. Keine Neuformatierung ganzer Module und keine neuen Laufzeitabhängigkeiten.

## Kompatibilität

- Öffentliche Signaturen, Standardwerte und Verhalten bestehender Aufrufe erhalten. Neue Funktionen bleiben optional. Alte Labs benötigen keine Migration.
- Gemeinsamer Python-2-/Python-3-Sprachumfang mit Skulpt. Keine Typannotationen, f-Strings, dataclasses oder Annahmen über moderne pygame-Erweiterungen. Division, Rundung und Reihenfolge explizit festlegen.
- Vorhandene Module bevorzugen. Ein neuer Laufzeitimport hätte Folgen für die Modulregistrierung in beiden Hosts und den ZIP-Export.
- Kein impliziter Zugriff auf Browser, DOM, DataLab oder private Host-Variablen. Keine Änderungen an FC_STEP, FC_DRAW oder der Eingabereihenfolge im ersten Block.
- Statische Geometrie beim Aufbau berechnen. Änderungen der logischen Größe erlauben gezielten Neuaufbau. Kein neues Polling, keine wachsenden Listen oder unbeschränkten Caches.
- Nur tatsächlich geprüfte Umgebungen als bestanden markieren. CPython, Skulpt, pygame-light und Standard-pygame getrennt ausweisen.

## Ablauf

Eine kurze Bestandsaufnahme pro Block. Danach implementieren und gezielt prüfen. Bei kleinen Änderungen einen fokussierten Testlauf und bei Bedarf eine gezielte Korrektur mit Wiederholung des betroffenen Tests vorsehen. Keine offenen Optimierungsschleifen. Bei Architekturkonflikten betroffenen Teil mit Fundstelle und konkreter Entscheidung dokumentieren. Unabhängige Arbeiten abschließen. Keine Tests abschwächen. Keine Installationen, Veröffentlichungen oder Änderungen an Agentenrechten im Startauftrag.

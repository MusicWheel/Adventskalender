# Adventskalender – Android-App

Ein Knopfdruck spielt ein zufälliges Weihnachtsjingle. Danach geht das Fenster auf und zeigt eine Zahl oder einen Joker.

## Regeln
* Im Topf liegen die Zahlen 1–24 (je einmal) und 6 Joker, also 30 Ziehungen. Jede Ziehung ist rein zufällig.
* Die Nummer bleibt stehen, bis der Knopf erneut gedrückt wird, auch nach einem Neustart der App.
* Einstellungen (oben rechts): Übersicht der gezogenen Nummern und «Alle Nummern zurücksetzen» mit Rückfrage.
* Wird die App während des Jingles verlassen, stoppt der Ton. Die gezogene Nummer ist danach sichtbar.

## Aufbau
| Pfad | Inhalt |
|---|---|
| `app/src/main/java/…/MainActivity.kt` | Android-Hülle, speichert den Spielstand |
| `app/src/main/assets/index.html` | Oberfläche |
| `app/src/main/assets/logik.js` | Spiellogik (Anzahl Zahlen und Joker oben in der Datei) |
| `app/src/main/assets/jingles/` | Acht Jingles (Rock, Punk, Dance-Pop), erzeugt mit `tools/jingles.py` |
| `tools/logik.test.js` | Tests: `node --test tools/logik.test.js` |
| `tools/lokal_bauen.sh` | APK ohne Gradle bauen |

## Build und Installation
Jeder Push auf `main` testet die Logik, baut die APK und legt sie unter **Releases** ab (Version `1.1.<Build-Nummer>`).
APK auf dem Handy herunterladen, antippen, «Unbekannte Apps» erlauben, installieren. Updates einfach darüber installieren, der Spielstand bleibt.
Der Signaturschlüssel liegt im Repository, darum sollte es **privat** bleiben.

## Lizenzen
Melodien: gemeinfrei, eigene Arrangements. Klänge: FluidR3 GM (MIT). Schriften: Grenze und Grenze Gotisch (SIL OFL, siehe `assets/fonts`).

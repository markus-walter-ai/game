# Operation Filmrolle: Sprachaufnahmen

Erzeugt alle 68 Sprechzeilen der Stadtrallye mit Qwen3-TTS, direkt in GitHub Actions.

## So bekommst du die Audiodateien

Der Workflow startet automatisch, sobald sich `tts/lines.json` oder das Skript ändert. Von Hand: **Actions**, dann **Sprachaufnahmen erzeugen**, dann **Run workflow**.

1. **Stimmen entwerfen:** pro Figur eine Referenzstimme (Kontrolle, Mara, Retuscheur, Archiv, Polizist).
2. **Sprechen:** sieben Jobs parallel, je Station einer, plus die Enden.
3. **Einsammeln:** alle MP3s landen im Ordner `audio/` dieses Repos und als Download `audio-komplett` unter dem Lauf.

Gefällt eine Stimme nicht: Datei in `audio/_ref/` löschen oder den Lauf mit „Stimmen neu entwerfen“ starten.

## Was passiert

- `tts/lines.json`: alle Zeilen mit Kennung (zum Beispiel `s4_07_M`), Sprecher und Text, dazu die Stimmbeschreibung pro Figur.
- `tts/generate.py`: entwirft pro Figur eine Stimme (VoiceDesign 1.7B), spricht dann alle Zeilen mit dieser Stimme (Base 0.6B) und mastert sie auf 48 kHz Stereo, minus 16 LUFS, Funkfilter für Kontrolle und Archiv.

## Hinweise

- Die Runner haben keine Grafikkarte, alles läuft auf der CPU. Durch die sieben parallelen Jobs dauert ein kompletter Lauf trotzdem nur so lange wie die längste Station.
- Der Rufname des Teams wird als „Agent“ gesprochen, damit eine Aufnahme für alle Teams passt.
- Die Modellnamen lassen sich über die Umgebungsvariablen `DESIGN_MODEL` und `BASE_MODEL` ändern.

## App

`app/index.html` ist die spielbare App (eine Datei mit eingebetteten Bildern). `app/app-template.html` ist der Quelltext, `tts/story.json` die Story; `app/build.py` baut daraus die fertige Seite. Die App spielt `audio/<Kennung>.mp3`, wenn die Datei neben ihr liegt, sonst spricht die Sprachausgabe des Geräts.

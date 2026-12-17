# Wissen auf die Ohren

Automatisch erzeugter Wissenschafts-Podcast (Texte: Claude, Stimme: Google Gemini TTS).
Feed: https://malteguth.github.io/hoerbuch-feed/feed.xml

## Ablauf einer Folge
1. Text schreiben (`texte/`, Abschnitte mit einer Zeile `---` trennen, ca. 4300 Wörter ≈ 30 Min).
2. `python3 -I tools/render.py OUT.mp3 TEXT.txt` (Gemini 2.5 Pro TTS, Stimme Charon, Stil „M1“: warm + ruhig-dokumentarisch; `--engine chirp` als kostenloser Fallback).
3. `python3 -I tools/publish.py --title ... --desc ... --mp3 OUT.mp3 --text TEXT.txt`
4. Commit + Push, dann `python3 -I tools/tg.py audio episodes/XYZ.mp3 "#N Titel" "Kurzinfo"`.

Telegram: `tools/tg.py fetch` liest neue Nachrichten (Telegram hält sie nur 24 h vor!).

## Kernpunkte und Mini-Quiz (Telegram)
Nach dem Veröffentlichen einer Folge `recap/<gleicher Name wie die MP3>.json` schreiben: 3 Kernpunkte und 3 Quizfragen
(Format und Längengrenzen stehen oben in `tools/recap.py`), dann `python3 -I tools/recap.py check recap/<datei>.json`
und mitcommitten. Gesendet wird nicht sofort, sondern im Abendlauf (20:43) mit `python3 -I tools/recap.py pending`,
damit Malte die Folge vorher hören kann. Das Skript setzt danach `"gesendet"` in der Datei; diese Änderung committen und pushen.
Erst kommen die Quizfragen als Telegram-Quiz, danach die Kernpunkte.

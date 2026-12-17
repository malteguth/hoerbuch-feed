# Wissen auf die Ohren

Automatisch erzeugter Wissenschafts-Podcast (Texte: Claude, Stimme: Google Gemini TTS).
Feed: https://malteguth.github.io/hoerbuch-feed/feed.xml

## Ablauf einer Folge
1. Text schreiben (`texte/`, Abschnitte mit einer Zeile `---` trennen, ca. 4300 Wörter ≈ 30 Min).
2. `python3 -I tools/render.py OUT.mp3 TEXT.txt` (Gemini 2.5 Pro TTS, Stimme Charon; `--engine chirp` als kostenloser Fallback).
3. `python3 -I tools/publish.py --title ... --desc ... --mp3 OUT.mp3 --text TEXT.txt --motif "..."`
   Erzeugt dabei automatisch ein Folgen-Cover in `covers/` (siehe unten).
4. Commit + Push, dann `python3 -I tools/tg.py audio episodes/XYZ.mp3 "#N Titel" "Kurzinfo"`.

Telegram: `tools/tg.py fetch` liest neue Nachrichten (Telegram hält sie nur 24 h vor!).

## Folgen-Cover
`tools/cover.py` macht pro Folge ein quadratisches JPG (1400 px) für `itunes:image` im Feed.
- Stil `rahmen` (Standard): KI-Illustration (Gemini 2.5 Flash Image, ca. 0,04 $/Bild) mit Band für Showname, Folgennummer und Titel.
- Stil `vollbild`: nur Illustration, kleine Nummer und Showname. Stil `vorlage`: ohne KI, kostenlos.
- `--motif` beschreibt das Bild (Englisch, ein klares Motiv, z. B. "a glowing jellyfish whose bell is a human brain"). Ohne `--motif` erfindet Gemini 3 Flash eins aus Titel und Beschreibung.
- Schlägt die Bild-API fehl, wird automatisch die Vorlage benutzt. `publish.py --cover-style none` lässt das Cover weg, `--new-cover` erneuert es beim Ersetzen einer Folge.

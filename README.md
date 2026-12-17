# Wissen auf die Ohren

Automatisch erzeugter Wissenschafts-Podcast (Texte: Claude, Stimme: Google Gemini TTS).
Feed: https://malteguth.github.io/hoerbuch-feed/feed.xml

## Ablauf einer Folge
1. Text schreiben (`texte/`, Abschnitte mit einer Zeile `---` trennen, ca. 4300 Wörter ≈ 30 Min).
2. `python3 -I tools/render.py OUT.mp3 TEXT.txt` (Gemini 2.5 Pro TTS, Stimme Charon; `--engine chirp` als kostenloser Fallback).
3. `python3 -I tools/music.py mix OUT.mp3 MIX.mp3` legt Intro-Jingle und leise Hintergrundmusik unter die Sprache (Thema aus `musik/`, Standard in `tools/music.py`; `--bed-db` regelt die Lautstärke, Standard -21 dB unter der Stimme). Bei `publish.py` dann `--mp3 MIX.mp3` verwenden.
4. `python3 -I tools/publish.py --title ... --desc ... --mp3 MIX.mp3 --text TEXT.txt`
5. Commit + Push, dann `python3 -I tools/tg.py audio episodes/XYZ.mp3 "#N Titel" "Kurzinfo"`.

Telegram: `tools/tg.py fetch` liest neue Nachrichten (Telegram hält sie nur 24 h vor!).

## Musik
Die Musik in `musik/` ist mit Google Lyria 2 (Vertex AI) erzeugt, Prompts in `musik/*/prompts.json`. Die Ausgaben gehören laut Google-Cloud-Bedingungen dem Nutzer und dürfen im öffentlichen Podcast laufen. Neues Thema: `python3 -I tools/music.py gen musik/NAME --intro "..." --bed "..."` (ca. 0,25 $).

# Wissen auf die Ohren

Automatisch erzeugter Wissenschafts-Podcast (Texte: Claude, Stimme: Google Gemini TTS).
Feed: https://malteguth.github.io/hoerbuch-feed/feed.xml

## Ablauf einer Folge
1. Text schreiben (`texte/`, Abschnitte mit einer Zeile `---` trennen, ca. 4300 Wörter ≈ 30 Min).
2. `python3 -I tools/render.py OUT.mp3 TEXT.txt` (Gemini 2.5 Pro TTS, Stimme Charon, Stil „M1“: warm + ruhig-dokumentarisch; `--engine chirp` als kostenloser Fallback).
3. `python3 -I tools/publish.py --title ... --desc ... --mp3 OUT.mp3 --text TEXT.txt`
4. Commit + Push, dann `python3 -I tools/tg.py audio episodes/XYZ.mp3 "#N Titel" "Kurzinfo"`.

Telegram: `tools/tg.py fetch` liest neue Nachrichten (Telegram hält sie nur 24 h vor!).

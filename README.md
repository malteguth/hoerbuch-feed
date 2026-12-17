# Wissen auf die Ohren

Automatisch erzeugter Wissenschafts-Podcast (Texte: Claude, Stimme: Google Gemini TTS).
Feed: https://malteguth.github.io/hoerbuch-feed/feed.xml

## Ablauf einer Folge
1. Text schreiben (`texte/`, Abschnitte mit einer Zeile `---` trennen, ca. 4300 Wörter ≈ 30 Min).
   Dazu eine Quellenliste `QUELLEN.txt` schreiben (wird nicht vorgelesen): eine Quelle pro Zeile,
   `Stichwort: Autoren (Jahr). Titel. Zeitschrift Band, Seiten. | https://doi.org/...`.
   Nur Studien und Bücher aufnehmen, die im Text wirklich vorkommen, und jede DOI/URL vor dem Eintragen
   nachprüfen (z. B. per WebFetch auf `https://api.crossref.org/works/<DOI>`). Was sich nicht prüfen lässt, ohne URL
   oder gar nicht aufnehmen. Ein Buch zum Weiterlesen ist willkommen.
2. `python3 -I tools/render.py OUT.mp3 TEXT.txt` (Gemini 2.5 Pro TTS, Stimme Charon; `--engine chirp` als kostenloser Fallback).
3. `python3 -I tools/publish.py --title ... --desc ... --mp3 OUT.mp3 --text TEXT.txt --sources QUELLEN.txt`
   (bei Serien zusätzlich `--series NAME --part N`). Der Feed baut daraus die Shownotes:
   Beschreibung, Serienhinweis und Quellenliste mit Links.
   Quellen oder Serie einer bestehenden Folge nachtragen: `publish.py --number N --sources QUELLEN.txt`.
4. Commit + Push, dann `python3 -I tools/tg.py audio episodes/XYZ.mp3 "#N Titel" "Kurzinfo"`.

Telegram: `tools/tg.py fetch` liest neue Nachrichten (Telegram hält sie nur 24 h vor!).

## Serien
Große Themen können als Serie mit 2 bis 6 Teilen laufen, z. B. „Geschichte des Universums“ in 4 Teilen.
- Themenliste (sonntags): höchstens eine Serie pro Liste anbieten, mit Teilezahl und Arbeitstiteln der Teile.
- Wählt Malte eine Serie: `python3 -I tools/serien.py add "NAME" "Teil 1" "Teil 2" ...` und committen.
- Folgen-Termin: `python3 -I tools/serien.py next` zeigt den nächsten offenen Teil (oder `null`). Eine laufende Serie
  belegt einen der zwei Wochentermine, bis sie fertig ist; der andere Termin bleibt für Einzelthemen.
  Jeder Teil muss für sich verständlich sein, kurz an den vorigen Teil anknüpfen und am Ende auf den nächsten neugierig machen.
- Im Feed heißt die Folge dann „NAME (Teil N/M): TITEL“. `python3 -I tools/serien.py list` zeigt den Stand.

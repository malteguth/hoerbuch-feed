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
2. `python3 -I tools/render.py OUT.mp3 TEXT.txt` (Gemini 2.5 Pro TTS, Stimme Charon, Stil „M1“: warm + ruhig-dokumentarisch; `--engine chirp` als kostenloser Fallback).
3. `python3 -I tools/music.py mix OUT.mp3 MIX.mp3` setzt den Intro-Jingle vor die Sprache; er blendet unter den ersten Worten aus (Thema aus `musik/`, Standard „kosmos“ in `tools/music.py`). Malte will keine Musik unter der ganzen Folge (17.12.); `--bed` (mit `--bed-db`) würde sie wieder einschalten.
4. `python3 -I tools/publish.py --title ... --desc ... --mp3 MIX.mp3 --text TEXT.txt --sources QUELLEN.txt --motif "..."`
   (bei Serien zusätzlich `--series NAME --part N`). Der Feed baut daraus die Shownotes:
   Beschreibung, Serienhinweis und Quellenliste mit Links.
   Erzeugt dabei automatisch ein Folgen-Cover in `covers/` (siehe unten).
   Quellen oder Serie einer bestehenden Folge nachtragen: `publish.py --number N --sources QUELLEN.txt --motif "..."`.
5. Commit + Push, dann `python3 -I tools/tg.py audio episodes/XYZ.mp3 "#N Titel" "Kurzinfo"`.

Telegram: `tools/tg.py fetch` liest neue Nachrichten (Telegram hält sie nur 24 h vor!).

## Vorrat (vorproduzierte Folgen)
Folgen können vorab fertig produziert werden und erscheinen dann an einem festen Termin. Jede liegt in `vorrat/SLUG/`
(`text.txt`, `quellen.txt`, `mix.mp3` mit Intro-Jingle, `recap.json`, `meta.json` mit title/desc/motif/teaser),
der Fahrplan in `vorrat/plan.json`. `python3 -I tools/vorrat.py due` nennt die fällige Folge (oder `null`),
`python3 -I tools/vorrat.py publish SLUG` veröffentlicht sie (Cover, Shownotes, Feed, Quiz-Datei) und räumt den Vorrat auf.
Danach wie gewohnt committen, pushen und `tg.py audio` mit `tg_title` und `teaser` aus der Ausgabe.
Serienteile im Vorrat: `meta.json` bekommt zusätzlich `"series": "NAME"` und `"part": N` (Serie muss in `serien.json` stehen).
`vorrat.py publish` setzt dann `--series/--part`, und `tg_title` enthält „NAME (Teil N/M)“. `serien.py next` überspringt Teile,
die schon fertig im Vorrat liegen; ist eine Serie komplett vorproduziert, liefert es `null`, und die freien Termine bleiben für Einzelthemen.
Beispiel: die Reihe „Kosten, Konten, Controlling“ (6 Teile) läuft so (Teile 2 und 3 auf Maltes Wunsch am 20.12. vorgezogen, danach montags bis 4.1.2027).

## Kernpunkte und Mini-Quiz (Telegram)
Nach dem Veröffentlichen einer Folge `recap/<gleicher Name wie die MP3>.json` schreiben: 3 Kernpunkte und 3 Quizfragen
(Format und Längengrenzen stehen oben in `tools/recap.py`), dann `python3 -I tools/recap.py check recap/<datei>.json`
und mitcommitten. Gesendet wird nicht sofort, sondern im Abendlauf (20:43) mit `python3 -I tools/recap.py pending`,
damit Malte die Folge vorher hören kann. Das Skript setzt danach `"gesendet"` in der Datei; diese Änderung committen und pushen.
Erst kommen die Quizfragen als Telegram-Quiz, danach die Kernpunkte.

## Serien
Große Themen können als Serie mit 2 bis 6 Teilen laufen, z. B. „Geschichte des Universums“ in 4 Teilen.
- Themenliste (sonntags): höchstens eine Serie pro Liste anbieten, mit Teilezahl und Arbeitstiteln der Teile.
- Wählt Malte eine Serie: `python3 -I tools/serien.py add "NAME" "Teil 1" "Teil 2" ...` und committen.
- Folgen-Termin: `python3 -I tools/serien.py next` zeigt den nächsten offenen Teil (oder `null`). Eine laufende Serie
  belegt einen der zwei Wochentermine, bis sie fertig ist; der andere Termin bleibt für Einzelthemen.
  Jeder Teil muss für sich verständlich sein, kurz an den vorigen Teil anknüpfen und am Ende auf den nächsten neugierig machen.
- Im Feed heißt die Folge dann „NAME (Teil N/M): TITEL“. `python3 -I tools/serien.py list` zeigt den Stand.

## Folgen-Cover
`tools/cover.py` macht pro Folge ein quadratisches JPG (1400 px) für `itunes:image` im Feed.
- Stil `rahmen` (Standard): KI-Illustration (Gemini 2.5 Flash Image, ca. 0,04 $/Bild) mit Band für Showname, Folgennummer und Titel.
- Stil `vollbild`: nur Illustration, kleine Nummer und Showname. Stil `vorlage`: ohne KI, kostenlos.
- `--motif` beschreibt das Bild (Englisch, ein klares Motiv, z. B. "a glowing jellyfish whose bell is a human brain"). Ohne `--motif` erfindet Gemini 3 Flash eins aus Titel und Beschreibung.
- Schlägt die Bild-API fehl, wird automatisch die Vorlage benutzt. `publish.py --cover-style none` lässt das Cover weg, `--new-cover` erneuert es beim Ersetzen einer Folge.

## Musik
Die Musik in `musik/` ist mit Google Lyria 2 (Vertex AI) erzeugt, Prompts in `musik/*/prompts.json`. Die Ausgaben gehören laut Google-Cloud-Bedingungen dem Nutzer und dürfen im öffentlichen Podcast laufen. Neues Thema: `python3 -I tools/music.py gen musik/NAME --intro "..." --bed "..."` (ca. 0,25 $).

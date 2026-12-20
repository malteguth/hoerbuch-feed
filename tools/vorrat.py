"""Vorproduzierte Folgen (vorrat/) zu festen Terminen veröffentlichen.
Jede Folge liegt fertig in vorrat/SLUG/: text.txt, quellen.txt, mix.mp3 (mit Intro-Jingle), recap.json, meta.json
(title, desc, motif, teaser; bei Serienteilen zusätzlich "series" und "part", Serie muss in serien.json stehen). Der Fahrplan steht in vorrat/plan.json: [{"slug": "...", "datum": "JJJJ-MM-TT"}, ...].
  python3 -I tools/vorrat.py list           -> Fahrplan anzeigen
  python3 -I tools/vorrat.py due            -> SLUG der fälligen Folge (Datum <= heute, Europe/Berlin) oder null
  python3 -I tools/vorrat.py publish SLUG   -> publish.py (Cover, Shownotes, Feed), recap/<mp3>.json anlegen,
                                               vorrat/SLUG + Planeintrag entfernen; gibt JSON mit mp3, tg_title, teaser aus
Danach wie gewohnt: git add -A, commit, push, tg.py audio <mp3> <tg_title> <teaser>.
"""
import datetime, json, os, shutil, subprocess, sys, zoneinfo
PLAN = "vorrat/plan.json"
plan = json.load(open(PLAN, encoding="utf-8")) if os.path.exists(PLAN) else []
today = datetime.datetime.now(zoneinfo.ZoneInfo("Europe/Berlin")).date().isoformat()
cmd = sys.argv[1] if len(sys.argv) > 1 else "list"

if cmd == "list":
    for p in sorted(plan, key=lambda p: p["datum"]):
        m = json.load(open(f"vorrat/{p['slug']}/meta.json", encoding="utf-8"))
        print(p["datum"], p["slug"], "-", (f"{m['series']} (Teil {m['part']}): " if m.get("series") else "") + m["title"])
elif cmd == "due":
    due = sorted((p for p in plan if p["datum"] <= today and os.path.isdir(f"vorrat/{p['slug']}")), key=lambda p: p["datum"])
    print(due[0]["slug"] if due else "null")
elif cmd == "publish":
    slug = sys.argv[2]; d = f"vorrat/{slug}"
    m = json.load(open(f"{d}/meta.json", encoding="utf-8"))
    subprocess.run(["python3", "-I", "tools/publish.py", "--title", m["title"], "--desc", m["desc"], "--mp3", f"{d}/mix.mp3",
                    "--text", f"{d}/text.txt", "--sources", f"{d}/quellen.txt", "--motif", m["motif"]]
                   + (["--series", m["series"], "--part", str(m["part"])] if m.get("series") else []), check=True)
    ep = max(json.load(open("episodes.json", encoding="utf-8")), key=lambda e: e["number"])
    assert ep["title"] == m["title"], "episodes.json: neueste Folge passt nicht"
    r = json.load(open(f"{d}/recap.json", encoding="utf-8")); r["episode"] = ep["number"]; r["title"] = m["title"]
    name = os.path.splitext(os.path.basename(ep["file"]))[0]
    os.makedirs("recap", exist_ok=True)
    json.dump(r, open(f"recap/{name}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    shutil.rmtree(d)
    json.dump([p for p in plan if p["slug"] != slug], open(PLAN, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    s = ep.get("series")
    tg_title = f"#{ep['number']} " + (f"{s['name']} (Teil {s['part']}/{s['parts']}): " if s else "") + m["title"]
    print(json.dumps({"mp3": ep["file"], "tg_title": tg_title, "teaser": m["teaser"]}, ensure_ascii=False))
else:
    sys.exit(__doc__)

"""Add or replace an episode, rebuild feed.xml, prune oldest MP3s above ~800 MB.
usage (run in repo root):
  new episode:     python3 -I tools/publish.py --title T --desc D --mp3 PATH --text PATH --sources QUELLEN.txt [--series NAME --part N]
  replace audio:   python3 -I tools/publish.py --number N --mp3 PATH --text PATH   (title/desc/sources/series are kept unless given)
  only metadata:   python3 -I tools/publish.py --number N [--title T] [--desc D] [--sources QUELLEN.txt] [--series NAME --part N]
QUELLEN.txt: one source per line, optionally followed by " | URL" (e.g. https://doi.org/...). Lines starting with # are ignored.
Series: --series must name an entry in serien.json (see tools/serien.py); the number of parts is taken from there
(or from --parts). The feed then titles the episode "NAME (Teil N/M): TITLE".
Cover: --motif M (English image motif, see tools/cover.py), --cover-style vorlage|rahmen|vollbild|none, --new-cover regenerates on replace.
"""
import argparse, json, os, re, shutil, subprocess, sys, time
ap = argparse.ArgumentParser()
for k in ("title", "desc", "mp3", "text", "sources", "series"): ap.add_argument("--" + k)
ap.add_argument("--number", type=int); ap.add_argument("--part", type=int); ap.add_argument("--parts", type=int)
ap.add_argument("--motif", help="what the episode cover should show (see tools/cover.py)")
ap.add_argument("--cover-style", default="rahmen", help="vorlage|rahmen|vollbild, or none for no episode cover")
ap.add_argument("--new-cover", action="store_true", help="regenerate the cover when replacing an episode")
a = ap.parse_args()
eps = json.load(open("episodes.json", encoding="utf-8"))
old = next((e for e in eps if e["number"] == a.number), None) if a.number else None
if not old and not (a.title and a.desc and a.mp3 and a.text):
    sys.exit("new episode needs --title --desc --mp3 --text")
if bool(a.mp3) != bool(a.text):
    sys.exit("--mp3 and --text go together")

def read_sources(path):
    out = []
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if not line or line.startswith("#"): continue
        text, _, url = line.partition(" | ")
        s = {"text": text.strip()}
        if url.strip(): s["url"] = url.strip()
        out.append(s)
    return out

ep = dict(old) if old else {"number": max([e["number"] for e in eps], default=0) + 1}
num = ep["number"]
if a.title: ep["title"] = a.title
if a.desc: ep["description"] = a.desc
if a.sources: ep["sources"] = read_sources(a.sources)
if a.series:
    plan = {s["name"]: s for s in (json.load(open("serien.json", encoding="utf-8")) if os.path.exists("serien.json") else [])}
    parts = a.parts or len(plan.get(a.series, {}).get("plan", []))
    if not a.part or not parts: sys.exit("series needs --part and a plan in serien.json (or --parts)")
    ep["series"] = {"name": a.series, "part": a.part, "parts": parts}
if a.mp3:
    slug = re.sub(r"[^a-z0-9]+", "-", ep["title"].lower().replace("ä","ae").replace("ö","oe").replace("ü","ue").replace("ß","ss")).strip("-")[:50]
    base = f"{num:03d}-{slug}"
    ver = int(time.time())
    # Ersetzte Audios bekommen neue URL + neue GUID, sonst behält Spotify die alte Fassung im Cache.
    audio = base + (f"-v{ver}" if old else "")
    if old:
        for k in ("file", "text"):
            if old.get(k) and os.path.exists(old[k]): os.remove(old[k])
    mp3, txt = f"episodes/{audio}.mp3", f"texte/{base}.txt"
    shutil.copy(a.mp3, mp3); shutil.copy(a.text, txt)
    dur = float(subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",mp3],capture_output=True,text=True).stdout)
    ep.update({"file": mp3, "text": txt, "duration": dur,
               "guid": f"wado-{num:03d}" + (f"-v{ver}" if old else ""),
               "published": old["published"] if old else int(time.time())})
img = ep.get("image") if not a.new_cover else None
if a.new_cover and ep.get("image") and os.path.exists(ep["image"]): os.remove(ep["image"])
if img and not os.path.exists(img): img = None
if not img and a.cover_style != "none" and ep.get("file"):
    base = os.path.splitext(os.path.basename(ep["file"]))[0]
    img = f"covers/{base}.jpg"; os.makedirs("covers", exist_ok=True)
    cmd = ["python3", "-I", "tools/cover.py", img, "--number", str(num), "--title", ep["title"], "--desc", ep["description"], "--style", a.cover_style]
    if a.motif: cmd += ["--motif", a.motif]
    if subprocess.run(cmd).returncode != 0: img = None
if img: ep["image"] = img
else: ep.pop("image", None)
if not ep.get("sources"):
    print("WARNUNG: Folge", num, "hat keine Quellen (--sources)", file=sys.stderr)
if old: eps.remove(old)
eps.append(ep)
eps.sort(key=lambda e: e["number"])
while sum(os.path.getsize(e["file"]) for e in eps) > 800e6 and len(eps) > 1:
    gone = eps.pop(0); os.remove(gone["file"]); print("pruned", gone["file"])
    if gone.get("image") and os.path.exists(gone["image"]): os.remove(gone["image"])
json.dump(eps, open("episodes.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
subprocess.run(["python3", "-I", "tools/feed.py"], check=True)
print(f"episode {num}: {ep['file']} ({ep['duration']/60:.1f} min, {len(ep.get('sources', []))} Quellen)")

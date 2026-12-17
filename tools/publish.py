"""Add or replace an episode, rebuild feed.xml, prune oldest MP3s above ~800 MB.
usage: python3 -I tools/publish.py --title T --desc D --mp3 PATH --text PATH [--number N] [--motif M] [--cover-style S|none] [--new-cover] (run in repo root)
Without --number a new episode number is assigned; with an existing number the audio/text are replaced.
"""
import argparse, json, os, re, shutil, subprocess, time
ap = argparse.ArgumentParser()
for k in ("title", "desc", "mp3", "text"): ap.add_argument("--" + k, required=True)
ap.add_argument("--number", type=int)
ap.add_argument("--motif", help="what the episode cover should show (see tools/cover.py)")
ap.add_argument("--cover-style", default="rahmen", help="vorlage|rahmen|vollbild, or none for no episode cover")
ap.add_argument("--new-cover", action="store_true", help="regenerate the cover when replacing an episode")
a = ap.parse_args()
eps = json.load(open("episodes.json", encoding="utf-8"))
num = a.number or (max([e["number"] for e in eps], default=0) + 1)
slug = re.sub(r"[^a-z0-9]+", "-", a.title.lower().replace("ä","ae").replace("ö","oe").replace("ü","ue").replace("ß","ss")).strip("-")[:50]
old = next((e for e in eps if e["number"] == num), None)
base = f"{num:03d}-{slug}"
if old:
    for k in ("file", "text") + (("image",) if a.new_cover else ()):
        if old.get(k) and os.path.exists(old[k]): os.remove(old[k])
    eps.remove(old)
mp3, txt = f"episodes/{base}.mp3", f"texte/{base}.txt"
shutil.copy(a.mp3, mp3); shutil.copy(a.text, txt)
img = old.get("image") if old and not a.new_cover else None
if img and not os.path.exists(img): img = None
if not img and a.cover_style != "none":
    img = f"covers/{base}.jpg"; os.makedirs("covers", exist_ok=True)
    cmd = ["python3", "-I", "tools/cover.py", img, "--number", str(num), "--title", a.title, "--desc", a.desc, "--style", a.cover_style]
    if a.motif: cmd += ["--motif", a.motif]
    if subprocess.run(cmd).returncode != 0: img = None
dur = float(subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",mp3],capture_output=True,text=True).stdout)
eps.append({"number": num, "title": a.title, "description": a.desc, "file": mp3,
            "guid": f"wado-{num:03d}" + (f"-v{int(time.time())}" if old else ""),
            "published": old["published"] if old else int(time.time()), "duration": dur, "text": txt, **({"image": img} if img else {})})
eps.sort(key=lambda e: e["number"])
while sum(os.path.getsize(e["file"]) for e in eps) > 800e6 and len(eps) > 1:
    gone = eps.pop(0); os.remove(gone["file"]); print("pruned", gone["file"])
    if gone.get("image") and os.path.exists(gone["image"]): os.remove(gone["image"])
json.dump(eps, open("episodes.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
subprocess.run(["python3", "-I", "tools/feed.py"], check=True)
print(f"episode {num}: {mp3} ({dur/60:.1f} min)")

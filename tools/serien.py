"""Plan and track multi-part series (serien.json). Run in repo root.
  python3 -I tools/serien.py add "Geschichte des Universums" "Der Urknall" "Die ersten Sterne" "Galaxien" "Das Ende"
        -> plans a new series with one working title per part (2-6 parts)
  python3 -I tools/serien.py next    -> JSON of the next part to produce of the oldest unfinished series, or "null"
  python3 -I tools/serien.py list    -> overview of all series with produced/planned parts
Produced parts are read from episodes.json (field series.name / series.part), so publish.py --series NAME --part N
is all it takes to mark a part as done. Parts that already lie finished in the Vorrat (vorrat/SLUG/meta.json with
"series" and "part", scheduled in vorrat/plan.json) count as planned: `next` skips them, they appear when vorrat.py publishes them.
"""
import json, os, sys, time
F = "serien.json"
ser = json.load(open(F, encoding="utf-8")) if os.path.exists(F) else []
eps = json.load(open("episodes.json", encoding="utf-8"))

def vorrat():
    """{(series, part): (datum, slug)} for finished parts waiting in vorrat/."""
    out = {}
    plan = json.load(open("vorrat/plan.json", encoding="utf-8")) if os.path.exists("vorrat/plan.json") else []
    for p in plan:
        f = f"vorrat/{p['slug']}/meta.json"
        if not os.path.exists(f): continue
        m = json.load(open(f, encoding="utf-8"))
        if m.get("series"): out[(m["series"], m["part"])] = (p["datum"], p["slug"])
    return out
V = vorrat()

def done(name):
    return {e["series"]["part"]: e["number"] for e in eps if e.get("series", {}).get("name") == name}

cmd = sys.argv[1] if len(sys.argv) > 1 else "list"
if cmd == "add":
    name, plan = sys.argv[2], sys.argv[3:]
    if not 2 <= len(plan) <= 6: sys.exit("2-6 Teile angeben")
    if any(s["name"] == name for s in ser): sys.exit("Serie existiert schon")
    ser.append({"name": name, "plan": plan, "created": time.strftime("%Y-%m-%d")})
    json.dump(ser, open(F, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"Serie '{name}' mit {len(plan)} Teilen geplant")
elif cmd == "next":
    for s in ser:
        d = done(s["name"])
        missing = [i for i in range(1, len(s["plan"]) + 1) if i not in d and (s["name"], i) not in V]
        if missing:
            p = missing[0]
            print(json.dumps({"series": s["name"], "part": p, "parts": len(s["plan"]), "working_title": s["plan"][p - 1],
                              "plan": s["plan"], "done": {str(k): v for k, v in sorted(d.items())}}, ensure_ascii=False))
            break
    else:
        print("null")
elif cmd == "list":
    for s in ser:
        d = done(s["name"])
        print(f"{s['name']} ({len(d)}/{len(s['plan'])} fertig)")
        for i, t in enumerate(s["plan"], 1):
            v = V.get((s["name"], i))
            print(f"  {i}. {t}" + (f"  -> Folge {d[i]}" if i in d else f"  -> Vorrat {v[1]}, erscheint {v[0]}" if v else ""))
    if not ser: print("keine Serien geplant")
else:
    sys.exit(__doc__)

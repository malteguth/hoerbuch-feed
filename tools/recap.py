"""Kernpunkte + Mini-Quiz zu einer Folge per Telegram (Env TELEGRAM_BOT_TOKEN, TG_CHAT_ID optional).
Pro Folge eine Datei recap/NNN-slug.json (gleicher Name wie die MP3), Format:
  {"episode": 2, "title": "...",
   "kernpunkte": ["...", "...", "..."],                       # genau 3, je max. 300 Zeichen
   "quiz": [{"frage": "...", "optionen": ["richtig", "falsch", ...],  # 2-3 Fragen, 3-4 Optionen,
             "richtig": 0, "erklaerung": "..."}]}             # Frage max. 300, Option max. 100, Erklärung max. 200
Reihenfolge beim Senden: erst das Quiz (Abrufen vor Nachlesen merkt sich besser), dann die Kernpunkte.
Die Optionen werden pro Frage fest gemischt, die richtige muss also nicht vorne stehen.
  python3 -I tools/recap.py check FILE...   -> nur prüfen
  python3 -I tools/recap.py send FILE       -> sofort senden (setzt "gesendet")
  python3 -I tools/recap.py pending         -> alle Dateien in recap/ ohne "gesendet" senden (für den Abendlauf)
"""
import glob, json, os, random, ssl, sys, time, urllib.request

def load(path):
    r = json.load(open(path, encoding="utf-8"))
    err = []
    if not isinstance(r.get("episode"), int): err.append("episode fehlt")
    if not r.get("title"): err.append("title fehlt")
    kp = r.get("kernpunkte", [])
    if len(kp) != 3: err.append("genau 3 kernpunkte nötig")
    err += [f"Kernpunkt {i+1} zu lang" for i, k in enumerate(kp) if not k or len(k) > 300]
    qs = r.get("quiz", [])
    if not 1 <= len(qs) <= 5: err.append("1-5 Quizfragen nötig")
    for i, q in enumerate(qs, 1):
        o = q.get("optionen", [])
        if not q.get("frage") or len(q["frage"]) > 300: err.append(f"Frage {i}: Text fehlt oder > 300")
        if not 2 <= len(o) <= 10 or any(not x or len(x) > 100 for x in o): err.append(f"Frage {i}: 2-10 Optionen à max. 100 Zeichen")
        if len(set(o)) != len(o): err.append(f"Frage {i}: doppelte Option")
        if not isinstance(q.get("richtig"), int) or not 0 <= q["richtig"] < len(o): err.append(f"Frage {i}: richtig ungültig")
        if len(q.get("erklaerung", "")) > 200: err.append(f"Frage {i}: Erklärung > 200")
    if err: sys.exit(f"{path}: " + "; ".join(err))
    return r

def api():
    tok = os.environ["TELEGRAM_BOT_TOKEN"]; cab = os.path.expanduser("~/.ccr/ca-bundle.crt")
    ctx = ssl.create_default_context(cafile=cab) if os.path.exists(cab) else ssl.create_default_context()
    def call(method, **params):
        req = urllib.request.Request(f"https://api.telegram.org/bot{tok}/{method}", data=json.dumps(params).encode(),
                                     headers={"Content-Type": "application/json"})
        for attempt in range(4):
            try:
                out = json.load(urllib.request.urlopen(req, context=ctx, timeout=60))
                if out.get("ok"): return out
                raise RuntimeError(out)
            except Exception as e:
                if attempt == 3: raise
                print(f"{method} fehlgeschlagen ({e}), neuer Versuch", file=sys.stderr); time.sleep(3 * (attempt + 1))
    return call

def send(path):
    r = load(path); call = api(); chat = os.environ.get("TG_CHAT_ID", "9227259491")
    n = len(r["quiz"])
    call("sendMessage", chat_id=chat, text=f"🧠 Mini-Quiz zu #{r['episode']} {r['title']}\n\n"
         f"{n} Fragen zum Merken. Erst antworten, dann kommen die Kernpunkte.")
    for i, q in enumerate(r["quiz"], 1):
        opts = list(enumerate(q["optionen"])); random.Random(q["frage"]).shuffle(opts)
        p = dict(chat_id=chat, question=f"{i}/{n} {q['frage']}"[:300], type="quiz", is_anonymous=False,
                 options=[{"text": t} for _, t in opts], correct_option_id=[j for j, _ in opts].index(q["richtig"]))
        if q.get("erklaerung"): p["explanation"] = q["erklaerung"]
        call("sendPoll", **p); time.sleep(1)
    call("sendMessage", chat_id=chat, text=f"📌 Die 3 Kernpunkte aus #{r['episode']} {r['title']}\n\n" +
         "\n\n".join(f"{i}. {k}" for i, k in enumerate(r["kernpunkte"], 1)))
    raw = json.load(open(path, encoding="utf-8")); raw["gesendet"] = int(time.time())
    with open(path, "w", encoding="utf-8") as fh: fh.write(json.dumps(raw, ensure_ascii=False, indent=2) + "\n")
    print("gesendet:", path)

if __name__ == "__main__":
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == "check":
        for f in args: load(f); print("ok:", f)
    elif cmd == "send": send(args[0])
    elif cmd == "pending":
        todo = [f for f in sorted(glob.glob("recap/*.json")) if "gesendet" not in json.load(open(f, encoding="utf-8"))]
        for f in todo: send(f)
        if not todo: print("nichts offen")
    else: sys.exit(__doc__)

# usage: render.py VOICE OUT.mp3 part1.txt part2.txt ...
import base64, json, os, ssl, subprocess, sys, tempfile, urllib.request
voice, out, parts = sys.argv[1], sys.argv[2], sys.argv[3:]
ctx = ssl.create_default_context(cafile=os.path.expanduser("~/.ccr/ca-bundle.crt"))
def synth(text, path):
    body = {"input": {"text": text}, "voice": {"languageCode": "de-DE", "name": voice},
            "audioConfig": {"audioEncoding": "MP3", "sampleRateHertz": 24000}}
    req = urllib.request.Request("https://texttospeech.googleapis.com/v1/text:synthesize",
        data=json.dumps(body).encode(), headers={"Content-Type": "application/json",
        "X-Goog-Api-Key": os.environ["GOOGLE_TTS_API_KEY"]})
    for attempt in range(3):
        try:
            r = urllib.request.urlopen(req, context=ctx, timeout=120); break
        except urllib.error.HTTPError as e:
            msg = e.read().decode()[:300]
            if attempt == 2: sys.exit(f"TTS error {e.code}: {msg}")
    open(path, "wb").write(base64.b64decode(json.load(r)["audioContent"]))
def chunks(text, limit=4000):
    cur = ""
    for para in [p.strip() for p in text.split("\n") if p.strip()]:
        if len((cur + "\n" + para).encode()) > limit and cur:
            yield cur; cur = para
        else:
            cur = (cur + "\n" + para).strip()
    if cur: yield cur
tmp = tempfile.mkdtemp()
files, n, total = [], 0, 0
subprocess.run(["ffmpeg","-loglevel","error","-f","lavfi","-i","anullsrc=r=24000:cl=mono","-t","1.2","-q:a","9",f"{tmp}/pause.mp3"],check=True)
for i, p in enumerate(parts):
    for c in chunks(open(p, encoding="utf-8").read()):
        f = f"{tmp}/c{n:03d}.mp3"; synth(c, f); files.append(f); n += 1; total += len(c)
    if i < len(parts) - 1: files.append(f"{tmp}/pause.mp3")
lst = f"{tmp}/list.txt"
open(lst, "w").write("".join(f"file '{f}'\n" for f in files))
subprocess.run(["ffmpeg","-loglevel","error","-y","-f","concat","-safe","0","-i",lst,"-ac","1","-ar","24000","-b:a","64k",out],check=True)
print(f"chunks={n} chars={total}")

"""Render an episode text to MP3 with Gemini TTS (default) or Chirp 3 HD.
usage: python3 -I tools/render.py OUT.mp3 TEXT.txt [--engine gemini|chirp] [--model gemini-2.5-pro-tts] [--voice Charon]
TEXT.txt: paragraphs separated by blank lines; a line '---' marks a section break (longer pause).
Env: GOOGLE_GEMINI_API_KEY (gemini) / GOOGLE_TTS_API_KEY (chirp). CA bundle ~/.ccr/ca-bundle.crt if present.
"""
import argparse, base64, hashlib, json, os, shutil, ssl, subprocess, sys, tempfile, time, urllib.request
ap = argparse.ArgumentParser()
ap.add_argument("out"); ap.add_argument("text")
ap.add_argument("--engine", default="gemini"); ap.add_argument("--model", default="gemini-2.5-pro-tts")
ap.add_argument("--voice", default="Charon")
ap.add_argument("--cache", default=os.path.expanduser("~/.cache/hoerbuch-tts"))
ap.add_argument("--style", default="Lies den folgenden Abschnitt eines deutschen Wissenschafts-Podcasts vor. Sprich wie ein warmer, souveräner Erzähler, irgendwo zwischen gutem Podcast-Host und Dokumentarfilm-Sprecher: ruhig und gelassen, eher tiefe Stimmlage, mäßiges Tempo, aber mit spürbarer Neugier und Wärme. Mach kurze Pausen nach Fragen und vor wichtigen Punkten, betone überraschende Stellen und lass gelegentlich ein leichtes Lächeln hören. Lies nur den Text nach dem Doppelpunkt vor, nicht diese Anweisung:")
a = ap.parse_args()
cab = os.path.expanduser("~/.ccr/ca-bundle.crt")
ctx = ssl.create_default_context(cafile=cab) if os.path.exists(cab) else ssl.create_default_context()

def post(url, body, key):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json", "X-Goog-Api-Key": key})
    for attempt in range(4):
        try:
            return json.load(urllib.request.urlopen(req, context=ctx, timeout=180))
        except Exception as e:
            msg = e.read().decode()[:400] if hasattr(e, "read") else str(e)
            print(f"retry {attempt}: {msg}", file=sys.stderr); time.sleep(10 * (attempt + 1))
    sys.exit("TTS failed")

def synth(text, path):
    if a.engine == "gemini":
        body = {"contents": [{"role": "user", "parts": [{"text": a.style + "\n\n" + text}]}],
                "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": a.voice}}}}}
        r = post(f"https://aiplatform.googleapis.com/v1/publishers/google/models/{a.model}:generateContent", body, os.environ["GOOGLE_GEMINI_API_KEY"])
        pcm = base64.b64decode(r["candidates"][0]["content"]["parts"][0]["inlineData"]["data"])
        open(path + ".pcm", "wb").write(pcm)
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "s16le", "-ar", "24000", "-ac", "1", "-i", path + ".pcm", path], check=True)
        os.remove(path + ".pcm")
    else:
        body = {"input": {"text": text}, "voice": {"languageCode": "de-DE", "name": f"de-DE-Chirp3-HD-{a.voice}"},
                "audioConfig": {"audioEncoding": "LINEAR16", "sampleRateHertz": 24000}}
        r = post("https://texttospeech.googleapis.com/v1/text:synthesize", body, os.environ["GOOGLE_TTS_API_KEY"])
        open(path, "wb").write(base64.b64decode(r["audioContent"]))

# split into sections, then chunks of paragraphs (~1800 chars for gemini = ~2 min audio)
limit = 1800 if a.engine == "gemini" else 4000
raw = open(a.text, encoding="utf-8").read()
sections = [s.strip() for s in raw.split("\n---\n") if s.strip()]
tmp = tempfile.mkdtemp(); seq = []; n = 0
def silence(sec):
    p = f"{tmp}/sil{sec}.wav"
    if not os.path.exists(p):
        subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono", "-t", str(sec), p], check=True)
    return p
for si, sec in enumerate(sections):
    paras = [p.strip() for p in sec.split("\n") if p.strip()]
    cur = ""
    chunks = []
    for p in paras:
        if cur and len(cur) + len(p) > limit: chunks.append(cur); cur = p
        else: cur = (cur + "\n" + p).strip()
    if cur: chunks.append(cur)
    for c in chunks:
        key = hashlib.sha1(json.dumps([a.engine, a.model, a.voice, a.style, c]).encode()).hexdigest()
        f = os.path.join(a.cache, key + ".wav")
        if not os.path.exists(f):
            os.makedirs(a.cache, exist_ok=True); synth(c, f + ".tmp.wav"); os.replace(f + ".tmp.wav", f)
        seq += [f, silence(0.6)]; n += 1
        print(f"chunk {n} ok", file=sys.stderr)
    if si < len(sections) - 1: seq.append(silence(1.8))
open(f"{tmp}/list.txt", "w").write("".join(f"file '{f}'\n" for f in seq))
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{tmp}/list.txt",
                "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ac", "1", "-ar", "24000", "-b:a", "64k", a.out], check=True)
print(f"done: {n} chunks")

"""Intro jingle + quiet background music for episodes.

Generate a music theme once with Google Lyria 2 (Vertex AI, ~0,06 $ per 30-s clip, output belongs to us):
  python3 -I tools/music.py gen musik/NAME --intro "PROMPT" --bed "PROMPT" [--beds 3]
Wrap a rendered narration (from tools/render.py) with the theme:
  python3 -I tools/music.py mix VOICE.mp3 OUT.mp3 [--theme musik/NAME] [--bed [--bed-db -21]]

A theme folder holds intro.mp3 (opening jingle) and bed-*.mp3 (30-s clips). Default: only the jingle, which fades
out under the first words (Maltes Wunsch, 17.12.). With --bed, the bed clips are chained with crossfades and looped
quietly under the whole narration, and the music swells again after the last word.
Env (gen only): GOOGLE_GEMINI_API_KEY. CA bundle ~/.ccr/ca-bundle.crt if present.
"""
import argparse, base64, glob, json, os, ssl, subprocess, sys, tempfile, time, urllib.request

DEFAULT_THEME = "musik/kosmos"  # Maltes Wahl, siehe musik/*/prompts.json
NEG = "vocals, singing, speech, voice, harsh, distorted, loud drums, aggressive"


def ff(*args):
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", *args], check=True)


def dur(path):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                                capture_output=True, text=True, check=True).stdout)


def lyria(prompt, out_wav, seed=None):
    cab = os.path.expanduser("~/.ccr/ca-bundle.crt")
    ctx = ssl.create_default_context(cafile=cab) if os.path.exists(cab) else ssl.create_default_context()
    inst = {"prompt": prompt, "negative_prompt": NEG}
    if seed is not None:
        inst["seed"] = seed
    body = json.dumps({"instances": [inst], "parameters": {}}).encode()
    url = "https://aiplatform.googleapis.com/v1/publishers/google/models/lyria-002:predict"
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json",
                                                          "X-Goog-Api-Key": os.environ["GOOGLE_GEMINI_API_KEY"]})
    for attempt in range(4):
        try:
            r = json.load(urllib.request.urlopen(req, context=ctx, timeout=180))
            open(out_wav, "wb").write(base64.b64decode(r["predictions"][0]["bytesBase64Encoded"]))
            return
        except Exception as e:
            msg = e.read().decode()[:400] if hasattr(e, "read") else str(e)
            print(f"retry {attempt}: {msg}", file=sys.stderr); time.sleep(10 * (attempt + 1))
    sys.exit("Lyria failed")


def gen(a):
    os.makedirs(a.theme, exist_ok=True)
    tmp = tempfile.mkdtemp()
    jobs = [("intro", a.intro, None)] + [(f"bed-{i + 1}", a.bed, 1000 + i) for i in range(a.beds)]
    for name, prompt, seed in jobs:
        w = f"{tmp}/{name}.wav"
        lyria(prompt, w, seed)
        # store each clip loudness-normalised, so the mix levels are the same for every theme
        ff("-i", w, "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", "44100", "-ac", "2", "-b:a", "160k",
           f"{a.theme}/{name}.mp3")
        print(f"{name} ok", file=sys.stderr)
    json.dump({"intro": a.intro, "bed": a.bed, "model": "lyria-002"},
              open(f"{a.theme}/prompts.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)


def mix(a):
    intro = f"{a.theme}/intro.mp3"
    beds = sorted(glob.glob(f"{a.theme}/bed-*.mp3"))
    if not os.path.exists(intro) or (a.bed and not beds):
        sys.exit(f"theme {a.theme} incomplete")
    tmp = tempfile.mkdtemp()
    vlen = dur(a.voice)
    lead, xf = a.lead, 3.0
    tail = a.tail if a.bed else 1.0
    total = lead + vlen + tail

    # one continuous music track: intro clip, then (only with --bed) bed clips chained with crossfades
    chain = [intro]
    if a.bed:
        chain += beds
        while sum(dur(c) for c in chain) - xf * (len(chain) - 1) < total + 5:
            chain += beds
    inputs, filt, prev = [], [], "0:a"
    for i, c in enumerate(chain):
        inputs += ["-i", c]
        if i:
            filt.append(f"[{prev}][{i}:a]acrossfade=d={xf}:c1=tri:c2=tri[m{i}]")
            prev = f"m{i}"
    filt.append(f"[{prev}]apad[pad]")
    music = f"{tmp}/music.wav"
    ff(*inputs, "-filter_complex", ";".join(filt), "-map", "[pad]", "-t", f"{total:.2f}", "-ac", "2", music)

    if a.bed:
        # gain envelope: full intro, duck under the voice, swell after the last word, fade out
        g = 10 ** (a.bed_db / 20)
        down0, down1 = lead - 2.0, lead + 1.5
        up0, up1 = lead + vlen + 0.3, lead + vlen + 2.0
        env = (f"if(lt(t,{down0}),1,if(lt(t,{down1}),1-(t-{down0})/{down1 - down0}*(1-{g}),"
               f"if(lt(t,{up0}),{g},if(lt(t,{up1}),{g}+(t-{up0})/{up1 - up0}*(1-{g})*0.7,0.7))))")
        mus = f"volume='{env}':eval=frame,afade=t=out:st={total - tail + 2.5:.2f}:d={tail - 2.5:.2f}"
    else:
        # default (Maltes Wunsch 17.12.): only the jingle, fading out under the first words
        down0, down1 = lead - 2.5, lead + 4.0
        mus = f"volume='if(lt(t,{down0}),1,if(lt(t,{down1}),1-(t-{down0})/{down1 - down0},0))':eval=frame"
    delay = int(lead * 1000)
    fc = (f"[0:a]{mus}[mus];"
          f"[1:a]aresample=44100,pan=stereo|c0=c0|c1=c0,adelay={delay}|{delay},apad[vox];"
          f"[mus][vox]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=11[out]")
    ff("-i", music, "-i", a.voice, "-filter_complex", fc, "-map", "[out]",
       "-ac", "1", "-ar", "44100", "-b:a", "80k", a.out)
    print(f"done: {a.out} ({dur(a.out) / 60:.1f} min)")


ap = argparse.ArgumentParser()
sub = ap.add_subparsers(dest="cmd", required=True)
g1 = sub.add_parser("gen"); g1.add_argument("theme"); g1.add_argument("--intro", required=True)
g1.add_argument("--bed", required=True); g1.add_argument("--beds", type=int, default=3)
m1 = sub.add_parser("mix"); m1.add_argument("voice"); m1.add_argument("out")
m1.add_argument("--theme", default=DEFAULT_THEME); m1.add_argument("--bed-db", type=float, default=-21)
m1.add_argument("--bed", action="store_true", help="quiet background music under the whole narration (default: intro only)")
m1.add_argument("--lead", type=float, default=8.0, help="seconds of intro music before the voice starts")
m1.add_argument("--tail", type=float, default=9.0, help="seconds of music after the last word")
a = ap.parse_args()
gen(a) if a.cmd == "gen" else mix(a)

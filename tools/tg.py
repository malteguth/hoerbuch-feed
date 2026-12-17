"""Telegram helper. Env TELEGRAM_BOT_TOKEN. Chat id via TG_CHAT_ID (default Malte's).
  python3 -I tools/tg.py fetch            -> prints new messages as JSON lines and confirms them
  python3 -I tools/tg.py send "text"      -> sends a text message (Markdown off)
  python3 -I tools/tg.py audio FILE TITLE [CAPTION]
"""
import json, os, ssl, subprocess, sys, urllib.parse, urllib.request
TOK = os.environ["TELEGRAM_BOT_TOKEN"]; CHAT = os.environ.get("TG_CHAT_ID", "9227259491")
cab = os.path.expanduser("~/.ccr/ca-bundle.crt")
ctx = ssl.create_default_context(cafile=cab) if os.path.exists(cab) else ssl.create_default_context()
API = f"https://api.telegram.org/bot{TOK}/"
def call(method, **params):
    data = urllib.parse.urlencode(params).encode()
    return json.load(urllib.request.urlopen(API + method, data=data, context=ctx, timeout=60))
cmd = sys.argv[1]
if cmd == "fetch":
    r = call("getUpdates", timeout=0)
    last = None
    for u in r.get("result", []):
        last = u["update_id"]; m = u.get("message") or u.get("edited_message") or {}
        if str(m.get("chat", {}).get("id")) != CHAT: continue
        print(json.dumps({"date": m.get("date"), "text": m.get("text") or m.get("caption") or "[kein Text]"}, ensure_ascii=False))
    if last is not None: call("getUpdates", offset=last + 1, timeout=0)
elif cmd == "send":
    text = sys.argv[2]
    for i in range(0, len(text), 4000): call("sendMessage", chat_id=CHAT, text=text[i:i+4000])
elif cmd == "audio":
    f, title = sys.argv[2], sys.argv[3]; cap = sys.argv[4] if len(sys.argv) > 4 else ""
    args = ["curl", "-s", API + "sendAudio", "--form-string", f"chat_id={CHAT}", "--form-string", f"title={title}",
            "--form-string", "performer=Wissen auf die Ohren", "--form-string", f"caption={cap}", "-F", f"audio=@{f}"]
    if os.path.exists("cover.jpg"): args += ["-F", "thumbnail=@cover.jpg"]
    out = subprocess.run(args, capture_output=True, text=True).stdout; print(json.loads(out).get("ok"))

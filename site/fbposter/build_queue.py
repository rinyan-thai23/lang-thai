"""fb/queue.json を作り、T040〜T100 の動画を R2（lang-thai-site の fb/v/）へ上げる。
文章は /mnt/project-files/posting/facebook/make_fb.py（fb.html と同じもの）から取る。
使い方: python3 site/fbposter/build_queue.py <動画を展開したフォルダ> [--no-video]
"""
import json, sys, urllib.parse, urllib.request
from datetime import date, timedelta
from pathlib import Path
ACCOUNT = "04b402248ae5c56d6d24177a0f812040"
API = f"https://api.cloudflare.com/client/v4/accounts/{ACCOUNT}/r2/buckets/lang-thai-site/objects/"
ORIGIN = "https://lang-thai-fb.rinyan.workers.dev"
FIRST, START = 40, date(2026, 12, 26)   # T040 = 12/26、以後1日1本

g = {}; exec(open("/mnt/project-files/posting/facebook/make_fb.py", encoding="utf-8").read(), g)
def put(key, data, ctype):
    req = urllib.request.Request(API + urllib.parse.quote(key), data=data, method="PUT",
                                 headers={"Authorization": "Bearer dummy", "Content-Type": ctype})
    urllib.request.urlopen(req, timeout=300).read()
items = []
src = Path(sys.argv[1]) if len(sys.argv) > 1 else None
for n in range(FIRST, 101):
    sid = f"T{n:03d}"
    items.append({"sid": sid, "date": (START + timedelta(n - FIRST)).isoformat(), "file": f"{sid}.mp4", "caption": g["cap"](sid)})
    if src and "--no-video" not in sys.argv:
        f = next(src.rglob(g["T"][sid]["video"]))
        put(f"fb/v/{sid}.mp4", f.read_bytes(), "video/mp4"); print("up", sid, flush=True)
put("fb/queue.json", json.dumps({"origin": ORIGIN, "items": items}, ensure_ascii=False).encode(), "application/json")
print(len(items), "items", items[0]["date"], "→", items[-1]["date"])

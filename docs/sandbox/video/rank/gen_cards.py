#!/usr/bin/env python3
"""横長「ランク別」動画の絵札（文字の名前の物）を作る。OpenRouter gpt-image-2 low, 1枚約$0.0064。
python3 gen_cards.py น ร อ   → img/น.jpg …（既にある絵はとばす。--force で作り直し）"""
import base64, concurrent.futures as cf, io, json, os, sys, urllib.request, urllib.error
from pathlib import Path
from PIL import Image
OUT = Path(__file__).resolve().parent / "img"
STYLE = ("Colored chalk drawing on a dark green school chalkboard, like a friendly teacher's quick sketch. "
         "Soft pastel chalk lines and fills, slightly smudged texture, one cute simple subject centered, "
         "lots of empty dark green board around it, no text, no letters, no frame. Subject: ")
SUBJ = {"ก": "a chicken (hen)", "น": "a small mouse", "ม": "a horse", "อ": "a round metal washbasin tub filled with water",
        "ร": "a small wooden Thai long-tail boat", "ง": "a friendly green snake",
        "ย": "a Thai temple guardian giant (yak) face, friendly", "ว": "a ring with a gem", "ด": "a smiling child",
        "ท": "a toy soldier", "ล": "a monkey", "ห": "a wooden chest box", "ต": "a turtle", "ค": "a water buffalo",
        "บ": "a green leaf", "ส": "a tiger", "ป": "a fish", "จ": "a plate", "ข": "an egg", "พ": "a Thai offering tray on a pedestal",
        "ช": "an elephant", "ผ": "a cute honey bee", "ถ": "a cloth shopping bag", "ณ": "a young Thai novice monk in an orange robe, smiling",
        "ธ": "a flag waving on a pole", "ศ": "a small traditional Thai open pavilion (sala) with a pointed roof", "ญ": "a smiling Thai woman",
        "ษ": "an old hermit sage with a long white beard", "ภ": "an old Chinese junk sailing ship", "ซ": "a short metal chain"}
def gen(ch):
    f = OUT / f"{ch}.jpg"
    if f.exists() and "--force" not in sys.argv:
        return ch, "skip"
    body = {"model": "openai/gpt-image-2", "size": "1024x1024", "quality": "low", "n": 1, "prompt": STYLE + SUBJ[ch]}
    req = urllib.request.Request("https://openrouter.ai/api/v1/images/generations", data=json.dumps(body).encode(),
                                 headers={"Authorization": "Bearer " + os.environ.get("OPENROUTER_API_KEY", "x"), "Content-Type": "application/json"})
    try:
        d = json.load(urllib.request.urlopen(req, timeout=300))
    except urllib.error.HTTPError as ex:
        return ch, f"error {ex.code}: {ex.read()[:200]!r}"
    OUT.mkdir(exist_ok=True)
    Image.open(io.BytesIO(base64.b64decode(d["data"][0]["b64_json"]))).convert("RGB").resize((720, 720), Image.LANCZOS).save(f, quality=88)
    return ch, d.get("usage", {}).get("cost")
if __name__ == "__main__":
    with cf.ThreadPoolExecutor(8) as ex:
        for r in ex.map(gen, [a for a in sys.argv[1:] if a != "--force"]):
            print(r)

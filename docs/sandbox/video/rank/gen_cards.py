#!/usr/bin/env python3
"""横長「ランク別」動画の絵札（文字の名前の物）を作る。OpenRouter gpt-image-2 low, 1枚約$0.0064。
python3 gen_cards.py น ร อ   → img/น.jpg …（既にある絵はとばす。--force で作り直し。--scene で場面の絵 img/scene_<字>.jpg）"""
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
        "ษ": "an old hermit sage with a long white beard", "ภ": "an old Chinese junk sailing ship", "ซ": "a short metal chain",
        # ほとんど出ない14字
        "ฉ": "a pair of small Thai brass finger cymbals tied together with a red string", "ฐ": "an ornate stone pedestal base",
        "ฟ": "a big cute smiling tooth", "ฝ": "a round cooking pot lid with a knob", "ฎ": "a golden pointed Thai classical dance crown",
        "ฏ": "an elephant handler's wooden hook stick", "ฒ": "a kind old grandfather with a walking stick", "ฮ": "a cute owl",
        "ฑ": "a friendly Thai mythical queen wearing a golden crown", "ฆ": "a Thai temple bell", "ฬ": "a star-shaped Thai kite flying",
        "ฃ": "a glass bottle", "ฅ": "a smiling person waving hello", "ฌ": "a big leafy tree"}
# 「どこで会う字か」の場面の絵（img/scene_<字>.jpg）
SCENE = {"ฉ": "a young woman pointing at herself while chatting happily with a friend at a cafe table",
         "ฝ": "rain falling from a gray cloud onto an open umbrella",
         "ฟ": "a cup of iced coffee in front of a Bangkok sky train at a station",
         "ฮ": "two friends laughing out loud together",
         "ฐ": "a TV news anchor desk with a government parliament building behind",
         "ฎ": "a thick law book with a judge's wooden gavel",
         "ฏ": "a business person in a suit politely refusing with one hand raised, documents on a desk",
         "ฒ": "traditional Thai cultural dancers in costume performing",
         "ฑ": "a museum hall with glass display cases and a product shelf",
         "ฆ": "a Buddhist monk in an orange robe at a temple, white clouds in the blue sky",
         "ฬ": "a wristwatch next to a soccer ball",
         "ฌ": "a dusty old dictionary book lying open",
         "ฃ": "a vintage manual typewriter", "ฅ": "a vintage manual typewriter"}
def gen(ch):
    sc = "--scene" in sys.argv
    f = OUT / (f"scene_{ch}.jpg" if sc else f"{ch}.jpg")
    if f.exists() and "--force" not in sys.argv:
        return ch, "skip"
    body = {"model": "openai/gpt-image-2", "size": "1024x1024", "quality": "low", "n": 1, "prompt": STYLE + (SCENE[ch] if sc else SUBJ[ch])}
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
        for r in ex.map(gen, [a for a in sys.argv[1:] if a not in ("--force", "--scene")]):
            print(r)

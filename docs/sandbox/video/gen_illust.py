"""フレーズ用のAIイラスト（四角いカード用）を OpenRouter の画像APIで作る。
python3 gen_illust.py  → img/<id 3桁>.jpg（640px）。1枚 約$0.0065（openai/gpt-image-2, low, 1024x1024）。
主人公（茶色ボブ・からし色Tシャツの日本人女性）と画風を STYLE で固定。場面は SCENES に英語で書く。
"""
import urllib.error, base64, io, json, os, sys, urllib.request, concurrent.futures as cf
from pathlib import Path
from PIL import Image

HERE = Path(__file__).resolve().parent
STYLE = ("Warm hand-drawn watercolor and colored-pencil illustration for a Thai language learning video icon. "
         "Main character: a friendly Japanese woman in her 20s with a short brown bob and a mustard-yellow t-shirt. "
         "Keep it SIMPLE and readable at small size: only the characters and one or two key props, large and close-up, "
         "plain soft cream background with at most a faint hint of the place, no busy scenery, no buildings, no temples. "
         "Soft warm pastel colors (cream, orange, green). Full-bleed square composition painted edge to edge: "
         "the color and paper texture fill all four corners, no circular vignette, no white border, no frame. "
         "Absolutely no text, letters or signs with writing. Scene: ")
# タイ人向け（--th）: 別チャンネル用。LINEスタンプ風。主人公＝バンコクの日系企業で働くタイ人女性。出力は img_th/
STYLE_TH = ("Cute LINE-sticker style kawaii chibi illustration for a Japanese language learning video icon: "
            "big heads, small bodies, thick rounded dark-brown outlines, flat pastel colors, simple shapes, very expressive faces. "
            "Main character: a cheerful young Thai woman in her mid-20s, long straight black hair in a high ponytail, tan skin, "
            "light sky-blue blouse with a small staff ID badge. When another person talks with her, it is usually a Japanese person "
            "(e.g. a Japanese man with short black hair and thin glasses in a navy shirt, or a Japanese customer or friend). "
            "Keep it SIMPLE and readable at small size: only the characters and one or two key props, large and close-up, "
            "plain soft pastel background, no busy scenery, no buildings. Full-bleed square composition filling all four corners, "
            "no circular vignette, no white border, no frame. Absolutely no text, letters or signs with writing. Scene: ")
TH = "--th" in sys.argv
OUT = HERE / ("img_th" if TH else "img")
SCENES = {
    42: "At a Thai street food stall, she smiles and points at one grilled pork skewer, the vendor auntie holds it up with tongs.",
    44: "She makes a small 'just a little' pinch gesture with thumb and finger while a vendor pours orange Thai milk tea into a cup.",
    46: "She happily receives a plastic bag with takeaway food boxes from a Thai vendor.",
}


def gen(pid):
    if (OUT / f"{pid:03d}.jpg").exists() and "--force" not in sys.argv:
        return pid, "skip"
    body = {"model": "openai/gpt-image-2", "size": "1024x1024", "quality": "low", "n": 1, "prompt": (STYLE_TH if TH else STYLE) + SCENES[pid]}
    req = urllib.request.Request("https://openrouter.ai/api/v1/images/generations", data=json.dumps(body).encode(),
                                 headers={"Authorization": "Bearer " + os.environ.get("OPENROUTER_API_KEY", "x"),
                                          "Content-Type": "application/json"})
    try:
        d = json.load(urllib.request.urlopen(req, timeout=300))
    except urllib.error.HTTPError as ex:  # 1枚失敗しても止めない（安全フィルタ等）
        return pid, f"error {ex.code}: {ex.read()[:200]!r}"
    im = Image.open(io.BytesIO(base64.b64decode(d["data"][0]["b64_json"]))).convert("RGB")
    OUT.mkdir(exist_ok=True)
    im.resize((640, 640), Image.LANCZOS).save(OUT / f"{pid:03d}.jpg", quality=88)
    return pid, d.get("usage", {}).get("cost")


if __name__ == "__main__":
    # python3 gen_illust.py lv1_extra.json  → その json の prompt から作る（既にある絵はとばす。--force で作り直し）
    # タイ人向け: python3 gen_illust.py lv1_extra.json --th  → img_th/
    args = [a for a in sys.argv[1:] if a not in ("--force", "--th")]
    if args and args[0].endswith(".json"):
        SCENES.update({e["id"]: (e.get("prompt_th") if TH else None) or e["prompt"] for e in json.loads((HERE / args[0]).read_text(encoding="utf-8")) if e.get("prompt")})
        ids = sorted({e["id"] for e in json.loads((HERE / args[0]).read_text(encoding="utf-8"))})
    else:
        ids = [int(x) for x in args] or list(SCENES)
    with cf.ThreadPoolExecutor(8) as ex:
        for r in ex.map(gen, ids):
            print(r)

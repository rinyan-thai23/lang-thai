"""動画の「台本（タイムライン）」と「音声トラック」を作る。

台帳 001-phrase300/phrase300.json と、すでにある1フレーズ音声だけを使う（TTSの追加なし）。
出力:
  data_<name>.js       … scene.html が読むタイムライン（何秒に何を出すか）
  build/audio_<name>.wav … 動画に入れる音声
  chapters_<name>.txt  … YouTube のチャプター（カテゴリの区切りがある時）
使い方:
  python3 docs/sandbox/video/build_video.py sample   # 30秒サンプル（3フレーズ）
  python3 docs/sandbox/video/build_video.py mid100   # 中級100フレーズ（約15分）
"""
from align_words import word_fracs, mora_weight
import json
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "001-phrase300"))
from speech_bounds import bounds  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
P300 = ROOT / "001-phrase300"
SR = 44100
SLOW = 0.7  # ゆっくり再生の速さ

# だれ向け: タイにいる（行く）日本人。「明日お店で使える」が一番うれしい。
CONFIGS = {
    "sample": {
        "title": {"top": "タイの屋台・カフェで", "main": "明日から使える", "num": "3", "tail": "フレーズ"},
        "pick": [
            {"id": 42, "img": "img/042.jpg", "emoji": "👉", "scene": "屋台で", "tip": "指さし＋これで、\n何でも買える最強フレーズ"},
            {"id": 44, "img": "img/044.jpg", "emoji": "🧋", "scene": "カフェで", "tip": "タイのドリンクは基本あまあま。\nこれで“ちょうどいい”に"},
            {"id": 46, "img": "img/046.jpg", "emoji": "🛍️", "scene": "お店で", "tip": "直訳は「家に帰る」。\n家に帰る＝持ち帰り！"},
        ],
        "chapters": False,
        "layout": "c",  # 問題中は絵が主役 → 答えで小さく（scene.html の lay-c）
    },
    # タイ人向け（別チャンネル）: タイ語を聞く → 3秒考える → 日本語（ひらがな＋タイ文字の読み）を3回
    "th_sample": {
        "edition": "th",
        "title": {"top": "ภาษาญี่ปุ่นใช้ได้จริงกับเพื่อนร่วมงาน", "main": "ประโยคสั้นๆ", "num": "3", "tail": " ประโยค",
                  "sub": "ฟังภาษาไทย → คิด 3 วินาที → พูดภาษาญี่ปุ่น"},
        "pick": [
            {"id": 21, "img": "img_th/021.jpg", "emoji": "✋", "scene_th": "ที่ทำงาน", "tip_th": "ちょっと = นิดนึง\nใช้ได้ทั้งกับเพื่อนและหัวหน้า"},
            {"id": 38, "img": "img_th/038.jpg", "emoji": "🐢", "scene_th": "ตอนคุย", "tip_th": "ฟังไม่ทันก็ไม่ต้องอาย\nคนญี่ปุ่นยินดีพูดช้าลงให้"},
            {"id": 50, "img": "img_th/050.jpg", "emoji": "😋", "scene_th": "ตอนกินข้าว", "tip_th": "พูดตอนกินข้าวกับคนญี่ปุ่น\nเขาจะดีใจมาก"},
        ],
        "chapters": False, "layout": "c", "fonts": True,
    },
    "th_lv1": {
        "edition": "th",
        "title": {"top": "ภาษาญี่ปุ่นใช้ได้จริงกับคนญี่ปุ่น", "main": "ภาษาญี่ปุ่นระดับต้น", "num": "100", "tail": " ประโยค",
                  "sub": "ฟังภาษาไทย → คิด 3 วินาที → พูดภาษาญี่ปุ่น"},
        "range": (1, 100),
        "extra": "th_extra.json",
        "chapters": True, "layout": "c", "fonts": True,
        "end": {"main": "ระดับต้น 100 ประโยค", "sub": "จบแล้ว! เก่งมาก 🎉"},
    },
    "th_lv2": {
        "edition": "th",
        "title": {"top": "ภาษาญี่ปุ่นใช้ได้จริงกับคนญี่ปุ่น", "main": "ภาษาญี่ปุ่นระดับกลาง", "num": "100", "tail": " ประโยค",
                  "sub": "ฟังภาษาไทย → คิด 3 วินาที → พูดภาษาญี่ปุ่น"},
        "range": (101, 200),
        "extra": "th_extra.json",
        "chapters": True, "layout": "c", "fonts": True,
        "end": {"main": "ระดับกลาง 100 ประโยค", "sub": "จบแล้ว! เก่งมาก 🎉"},
    },
    "th_lv3": {
        "edition": "th",
        "title": {"top": "ภาษาญี่ปุ่นใช้ได้จริงกับคนญี่ปุ่น", "main": "ภาษาญี่ปุ่นระดับสูง", "num": "100", "tail": " ประโยค",
                  "sub": "ฟังภาษาไทย → คิด 3 วินาที → พูดภาษาญี่ปุ่น"},
        "range": (201, 300),
        "extra": "th_extra.json",
        "chapters": True, "layout": "c", "fonts": True,
        "end": {"main": "ระดับสูง 100 ประโยค", "sub": "ครบ 300 ประโยคแล้ว! 🎉"},
    },
    "lv1": {
        "title": {"top": "クイズで覚える タイ語", "main": "初級フレーズ", "num": "100", "tail": "",
                  "sub": "日本語 → 3秒で考える → タイ語"},
        "range": (1, 100),
        "extra": "lv1_extra.json",  # 絵文字・場面・ワンポイント・絵の指示（Claude作）。絵は gen_illust.py lv1_extra.json
        "chapters": True,
        "layout": "c",
        "fonts": True,  # 3回の再生でタイ文字フォントを変える（ふつう体→教科書体→手書き風）
        "end": {"main": "初級100フレーズ", "sub": "完走！おつかれさま 🎉"},
    },
    "lv3": {
        "title": {"top": "クイズで覚える タイ語", "main": "上級フレーズ", "num": "100", "tail": "",
                  "sub": "日本語 → 3秒で考える → タイ語"},
        "range": (201, 300),
        "extra": "lv3_extra.json",  # 絵文字・場面・ワンポイント・絵の指示（Claude作）
        "chapters": True,
        "layout": "c",
        "fonts": True,
        "end": {"main": "上級100フレーズ", "sub": "全300フレーズ 完走！🎉"},
    },
    "mid100": {
        "title": {"top": "クイズで覚える タイ語", "main": "中級フレーズ", "num": "100", "tail": "",
                  "sub": "日本語 → 3秒で考える → タイ語"},
        "range": (101, 200),
        "extra": "mid100_extra.json",  # 絵文字・場面・ワンポイント（Claudeサブエージェント作）＋絵の指示
        "chapters": True,
        "layout": "c",
        "fonts": True,
        "end": {"main": "中級100フレーズ", "sub": "完走！おつかれさま 🎉"},
    },
}


def ff(*args):
    p = subprocess.run(["ffmpeg", "-loglevel", "error", "-y", *args], capture_output=True)
    if p.returncode:
        raise RuntimeError(p.stderr.decode(errors="replace"))


def wav_sec(p):
    with wave.open(str(p)) as w:
        return w.getnframes() / w.getframerate()


def hms(t):
    t = int(t)
    return f"{t // 60}:{t % 60:02d}" if t < 3600 else f"{t // 3600}:{t % 3600 // 60:02d}:{t % 60:02d}"


def short_cfg(sid):
    """ショート企画台帳（001-phrase300/shorts/shorts.json、タイ人向けは T001〜 で shorts_th.json）の1本 → CONFIG。縦・3フレーズ・レイアウトC・3フォント。"""
    th = sid[0] == "T"
    sh = json.loads((P300 / "shorts" / ("shorts_th.json" if th else "shorts.json")).read_text(encoding="utf-8"))
    s = next(x for x in sh["shorts"] if x["sid"] == sid)
    if th:
        ex = {e["id"]: e for e in json.loads((HERE / "th_extra.json").read_text(encoding="utf-8"))}
        return {"edition": "th", "title": {"top": s["title"], "main": s["hook"], "num": str(len(s["phrases"])), "tail": " ประโยค พูดได้เลย"},
                "short": True, "pick": [ex[p["id"]] for p in s["phrases"]], "chapters": False, "layout": "c", "fonts": True,
                "intro_gap": 2.4}
    extra = {}
    for f in ("lv1_extra.json", "mid100_extra.json", "lv3_extra.json", "new_extra.json"):
        extra.update({e["id"]: e for e in json.loads((HERE / f).read_text(encoding="utf-8"))})
    return {"title": {"top": s["title"], "main": s["hook"], "num": str(len(s["phrases"])), "tail": "フレーズで言える"},
            "short": True,
            "pick": [extra[p["id"]] for p in s["phrases"]], "chapters": False, "layout": "c", "fonts": True,
            "intro_gap": 2.4}


def main():
    name = sys.argv[1] if len(sys.argv) > 1 else "sample"
    cfg = short_cfg(name) if name[:1] in "ST" and name[1:].isdigit() else CONFIGS[name]
    TH = cfg.get("edition") == "th"
    db = json.loads((P300 / "phrase300.json").read_text(encoding="utf-8"))
    by_id = {p["id"]: p for p in db["phrases"]}
    new = P300 / "shorts" / "new_phrases.json"  # ショート用の新フレーズ（id 901〜, make_new_phrases.py）
    if new.exists():
        by_id.update({p["id"]: p for p in json.loads(new.read_text(encoding="utf-8"))["phrases"]})
    if "pick" in cfg:
        pick = cfg["pick"]
    else:
        extra = {e["id"]: e for e in json.loads((HERE / cfg["extra"]).read_text(encoding="utf-8"))}
        a, b = cfg["range"]
        pick = [extra[i] for i in range(a, b + 1)]

    td = Path(tempfile.mkdtemp())
    parts, t, n = [], 0.0, 0

    def add(dst):
        nonlocal t
        s = t
        parts.append(dst)
        t += wav_sec(dst)
        return s, t

    def clip(src, speed=1.0, trim=None):
        nonlocal n
        n += 1
        dst = td / f"c{n:04d}.wav"
        af = []
        if trim:
            af.append(f"atrim={trim[0]}:{trim[1]},asetpts=PTS-STARTPTS")
        if speed != 1.0:
            af.append(f"atempo={speed}")
        af.append(f"aresample={SR}")
        ff("-i", str(src), "-ac", "1", "-ar", str(SR), "-af", ",".join(af), str(dst))
        return add(dst)

    cache = {}

    def gen(expr, d):
        key = (expr, d)
        if key not in cache:
            nonlocal n
            n += 1
            dst = td / f"g{n:04d}.wav"
            ff("-f", "lavfi", "-i", f"aevalsrc='{expr}':s={SR}:d={d}", "-ac", "1", str(dst))
            cache[key] = dst
        return add(cache[key])

    def gap(sec):
        return gen("0", round(sec, 3))

    chime = "sin(2*PI*784*t)*exp(-6*t)*0.45+sin(2*PI*1568*t)*exp(-9*t)*0.12"
    chime_up = "(sin(2*PI*659*t)*lt(t,0.12)+sin(2*PI*988*t)*gte(t,0.12))*exp(-5*(t-0.12*gte(t,0.12)))*0.4"
    tick = "sin(2*PI*1320*t)*exp(-40*t)*0.35"

    # ---- オープニング（フック） ----
    gap(0.25)
    gen(chime_up, 0.9)
    gap(cfg.get("intro_gap", 1.6 if not cfg["chapters"] else 2.4))
    intro_end = t

    items, chapters = [], []
    for i, pk in enumerate(pick):
        p = by_id[pk["id"]]
        cat = p["category"]["th"] if TH else p["category"]["ja"]
        if cfg["chapters"] and (not chapters or chapters[-1]["name"] != cat):
            s, _ = gen(chime_up, 0.9)
            gap(1.3)
            chapters.append({"no": len(chapters) + 1, "name": cat, "s": round(s, 3), "e": round(t, 3)})
        if TH:  # 問題＝タイ語、答え＝日本語（かな）。読みはタイ文字、意味はタイ語
            jw = p["ja_words"]
            it = {"no": i + 1, "id": p["id"], "emoji": pk["emoji"], "img": pk.get("img", ""), "scene": pk.get("scene_th", ""),
                  "tip": pk.get("tip_th") or p.get("tips", {}).get("th", ""), "cat": p["category"].get("th", cat),
                  "ja": p["th"], "th": "".join(w["kana"] for w in jw), "reading": " ".join(w["reading"]["th"] for w in jw),
                  "words": [{"th": w["kana"], "r": w["reading"]["th"], "m": w["meaning"]["th"]} for w in jw]}
        else:
            it = {"no": i + 1, "id": p["id"], "emoji": pk["emoji"], "img": pk.get("img", ""), "scene": pk["scene"], "tip": pk["tip"],
                  "cat": cat, "ja": p["audio"]["ja"]["tts_text"], "th": p["th"], "reading": p["reading"]["ja"],
                  "words": [{"th": w["th"], "r": w["reading"]["ja"], "m": w["meaning"]["ja"]} for w in p["words"]]}
        it["start"] = t
        gen(chime, 0.5)
        gap(0.1)
        qa, aa = (p["audio"]["th"], p["audio"]["ja"]) if TH else (p["audio"]["ja"], p["audio"]["th"])
        kf = P300 / "output" / "audio" / f"{p['id']:03d}_ja_kana.mp3"
        if TH and kf.exists():  # 読みがまぎらわしい漢字（大事＝おおごと 等）は、ひらがなから作った音声を使う
            b = bounds(kf)
            aa = {"file": str(kf.relative_to(P300)), "speech": [b[0], b[1]]}
        it["ja_t"] = clip(P300 / qa["file"], trim=qa["speech"])
        gap(0.35)
        cd0 = t
        for _ in range(3):  # カウントダウン 3,2,1（考える時間）
            gen(tick, 0.5)
        it["cd_t"] = (cd0, t)
        th = aa
        # 単語が光るタイミング: 声が出ている所と音節数から（align_words.py）。日本語は拍の数で
        fr = word_fracs(P300 / th["file"], th["speech"], [w["th"] for w in it["words"]], mora_weight if TH else None)
        plays = []
        for kind, speed, after in (("ans", 1.0, 0.45), ("slow", SLOW, 0.45), ("again", 1.0, 0.8)):
            s, e = clip(P300 / th["file"], speed=speed, trim=th["speech"])
            ws = [(round(s + (e - s) * a, 3), round(s + (e - s) * b, 3)) for a, b in fr]
            plays.append({"kind": kind, "speed": speed, "s": round(s, 3), "e": round(e, 3), "w": ws})
            gap(after)
        it["plays"] = plays
        it["end"] = t
        items.append(it)

    # ---- エンディング ----
    outro_s = t
    gen(chime_up, 0.9)
    gap(2.6)
    total = t

    for it in items:
        for k in ("start", "end"):
            it[k] = round(it[k], 3)
        for k in ("ja_t", "cd_t"):
            it[k] = [round(x, 3) for x in it[k]]

    data = {"edition": cfg.get("edition", ""), "name": name, "total": round(total, 3), "title": cfg["title"], "end": cfg.get("end"), "layout": cfg.get("layout", ""), "fonts": cfg.get("fonts", False), "short": cfg.get("short", False),
            "intro_end": round(intro_end, 3), "outro": round(outro_s, 3), "items": items,
            "chapters": chapters, "credit": "ภาษาญี่ปุ่น 300 วลี" if TH else "フレーズ300 / Lang Thai"}
    (HERE / f"data_{name}.js").write_text(
        "window.VIDEO = " + json.dumps(data, ensure_ascii=False, indent=1) + ";\n", encoding="utf-8")
    if chapters:
        lines = ["0:00 " + ("เริ่มต้น" if TH else "はじめに")] + [f"{hms(c['s'])} {c['no']}. {c['name']}" for c in chapters] + [f"{hms(outro_s)} " + ("ตอนจบ" if TH else "おわりに")]
        (HERE / f"chapters_{name}.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")

    lst = td / "list.txt"
    lst.write_text("".join(f"file '{p}'\n" for p in parts))
    (HERE / "build").mkdir(exist_ok=True)
    ff("-f", "concat", "-safe", "0", "-i", str(lst), "-c", "pcm_s16le", str(HERE / "build" / f"audio_{name}.wav"))
    print(f"{name}: total {hms(total)} ({total:.1f}s)  items {len(items)}  chapters {len(chapters)}")


if __name__ == "__main__":
    main()

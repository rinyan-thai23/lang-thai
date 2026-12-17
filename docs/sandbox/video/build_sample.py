"""30秒サンプル動画の「台本（タイムライン）」と「音声トラック」を作る。

台帳 001-phrase300/phrase300.json と、すでにある1フレーズ音声だけを使う（TTSの追加なし）。
出力:
  sample_data.js   … scene.html が読むタイムライン（何秒に何を出すか）
  build/audio.wav  … 動画に入れる音声
使い方:
  python3 docs/sandbox/video/build_sample.py
"""
import json
import subprocess
import tempfile
import wave
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
P300 = ROOT / "001-phrase300"
SR = 44100

# だれ向け: タイにいる（行く）日本人。「明日お店で使える」が一番うれしい。
TITLE = {"top": "タイの屋台・カフェで", "main": "明日から使える", "num": "3", "tail": "フレーズ"}
PICK = [
    {"id": 42, "emoji": "👉", "scene": "屋台で", "tip": "指さし＋これで、\n何でも買える最強フレーズ"},
    {"id": 44, "emoji": "🧋", "scene": "カフェで", "tip": "タイのドリンクは基本あまあま。\nこれで“ちょうどいい”に"},
    {"id": 46, "emoji": "🛍️", "scene": "お店で", "tip": "直訳は「家に帰る」。\n家に帰る＝持ち帰り！"},
]
SLOW = 0.7  # ゆっくり再生の速さ


def ff(*args):
    p = subprocess.run(["ffmpeg", "-loglevel", "error", "-y", *args], capture_output=True)
    if p.returncode:
        raise RuntimeError(p.stderr.decode(errors="replace"))


def wav_sec(p):
    with wave.open(str(p)) as w:
        return w.getnframes() / w.getframerate()


def main():
    db = json.loads((P300 / "phrase300.json").read_text(encoding="utf-8"))
    by_id = {p["id"]: p for p in db["phrases"]}
    td = Path(tempfile.mkdtemp())
    parts, t = [], 0.0
    n = 0

    def clip(src, speed=1.0, trim=None, gain=1.0):
        nonlocal t, n
        n += 1
        dst = td / f"c{n:03d}.wav"
        af = []
        if trim:
            af.append(f"atrim={trim[0]}:{trim[1]},asetpts=PTS-STARTPTS")
        if speed != 1.0:
            af.append(f"atempo={speed}")
        if gain != 1.0:
            af.append(f"volume={gain}")
        af.append(f"aresample={SR}")
        ff("-i", str(src), "-ac", "1", "-ar", str(SR), "-af", ",".join(af), str(dst))
        s = t
        parts.append(dst)
        t += wav_sec(dst)
        return s, t

    def gen(expr, d):
        nonlocal t, n
        n += 1
        dst = td / f"g{n:03d}.wav"
        ff("-f", "lavfi", "-i", f"aevalsrc='{expr}':s={SR}:d={d}", "-ac", "1", str(dst))
        s = t
        parts.append(dst)
        t += wav_sec(dst)
        return s, t

    def gap(sec):
        return gen("0", sec)

    chime = "sin(2*PI*784*t)*exp(-6*t)*0.45+sin(2*PI*1568*t)*exp(-9*t)*0.12"
    chime_up = "(sin(2*PI*659*t)*lt(t,0.12)+sin(2*PI*988*t)*gte(t,0.12))*exp(-5*(t-0.12*gte(t,0.12)))*0.4"
    tick = "sin(2*PI*1320*t)*exp(-40*t)*0.35"

    # ---- オープニング（フック） ----
    gap(0.25)
    gen(chime_up, 0.9)
    gap(1.6)
    intro_end = t

    items = []
    for i, pk in enumerate(PICK):
        p = by_id[pk["id"]]
        it = {"no": i + 1, "id": p["id"], "emoji": pk["emoji"], "scene": pk["scene"], "tip": pk["tip"],
              "ja": p["audio"]["ja"]["tts_text"], "ja_full": p["ja"], "th": p["th"], "reading": p["reading"]["ja"],
              "words": [{"th": w["th"], "r": w["reading"]["ja"], "m": w["meaning"]["ja"]} for w in p["words"]]}
        it["start"] = t
        gen(chime, 0.5)
        gap(0.1)
        ja = p["audio"]["ja"]
        it["ja_t"] = clip(P300 / ja["file"], trim=ja["speech"])
        gap(0.35)
        # カウントダウン 3,2,1（考える時間）
        cd0 = t
        for _ in range(3):
            gen(tick, 0.5)
        it["cd_t"] = (cd0, t)
        th = p["audio"]["th"]
        sp = th["speech"]
        lens = [max(1, len(w["th"])) for w in p["words"]]
        plays = []
        for kind, speed, after in (("ans", 1.0, 0.45), ("slow", SLOW, 0.45), ("again", 1.0, 0.8)):
            s, e = clip(P300 / th["file"], speed=speed, trim=sp)
            # 単語の光るタイミング: 文字数で割り振る目安
            tot, acc, ws = sum(lens), 0, []
            for L in lens:
                a = s + (e - s) * acc / tot
                acc += L
                ws.append((round(a, 3), round(s + (e - s) * acc / tot, 3)))
            plays.append({"kind": kind, "speed": speed, "s": round(s, 3), "e": round(e, 3), "w": ws})
            gap(after)
        it["plays"] = plays
        it["end"] = t
        items.append(it)

    # ---- エンディング（まとめ） ----
    outro_s = t
    gen(chime_up, 0.9)
    gap(2.6)
    total = t

    for it in items:
        it["start"] = round(it["start"], 3)
        it["end"] = round(it["end"], 3)
        it["ja_t"] = [round(x, 3) for x in it["ja_t"]]
        it["cd_t"] = [round(x, 3) for x in it["cd_t"]]

    data = {"total": round(total, 3), "title": TITLE, "intro_end": round(intro_end, 3),
            "outro": round(outro_s, 3), "items": items, "credit": "フレーズ300 / Lang Thai"}
    (HERE / "sample_data.js").write_text(
        "window.VIDEO = " + json.dumps(data, ensure_ascii=False, indent=1) + ";\n", encoding="utf-8")

    lst = td / "list.txt"
    lst.write_text("".join(f"file '{p}'\n" for p in parts))
    (HERE / "build").mkdir(exist_ok=True)
    ff("-f", "concat", "-safe", "0", "-i", str(lst), "-c", "pcm_s16le", str(HERE / "build" / "audio.wav"))
    print(f"total {total:.2f}s  items {len(items)}  -> sample_data.js, build/audio.wav")


if __name__ == "__main__":
    main()

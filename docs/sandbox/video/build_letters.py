#!/usr/bin/env python3
"""003 タイ文字（子音44字）の Shorts（縦）用タイムラインと音声を作る。TTS の追加なし（既存の音声だけ）。

だれ向け: タイ文字がミミズに見えて読めない日本人の初心者。
なぜ見る: 1文字に母音・声調がくっついて、音といっしょに「読めた！」が1分ちょっとで体験できる。
         最後に「ここまでの字だけで読める単語」で、すぐ使える言葉に変わる。

使い方: python3 build_letters.py L01        → data_L01.js と build/audio_L01.wav
       node render.mjs v L01 3              → L01_9x16.mp4（SCENE は自動で scene_letters.html）
       python3 build_letters.py all         → L01〜L44 のデータを全部
"""
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LET = ROOT / "003-thai-letters"
AUD = ROOT / "docs" / "003-thai-letters"
sys.path.insert(0, str(LET))
sys.path.insert(0, str(ROOT / "site"))
import build as B  # noqa: E402  003 の build.py（combo の並び・読み・単語カードをそのまま使う）
from letters import CLASS_JA, LETTERS  # noqa: E402
from words_combo import word_cards  # noqa: E402

SR = 44100
# 1コマの間（秒）。ページ（letters.js）より詰めてテンポよく
PRE, POST, MINA = 0.62, 0.42, 0.55
WPRE, WPOST = 1.0, 1.15
HOOK, WTITLE, END = 3.4, 1.7, 3.6
NWORDS = 5


def decode(path: Path) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "s16le", "-ac", "1", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768


def seq_for(idx: int, amap: dict) -> list:
    """003 のページと同じ「合体」の並び（build.combo と同じ）。"""
    ch, cls, ini, fin, name, name_ja, kind, note = LETTERS[idx]
    B.AMAP = amap
    html = B.combo(idx)
    m = re.search(r'id="combo-data">(.*?)</script>', html, re.S)
    return json.loads(m.group(1).replace("<\\/", "</")) if m else []


def build(no: int) -> None:
    idx = no - 1
    ch, cls, ini, fin, name, name_ja, kind, note = LETTERS[idx]
    d = AUD / "audio" / f"{no:02d}"
    amap = {k: f"audio/{no:02d}/{v}" for k, v in json.loads((d / "map.json").read_text(encoding="utf-8")).items()}
    seq = seq_for(idx, amap)
    lessons = B.parse(LET / "lessons" / f"{no:02d}.txt")
    # 単語: LEVEL 8（ここまでの字だけで読める）→ 9 → 10 の順に、音声があるものを5つ
    words = []
    for lv in (8, 9, 10, 11):
        for blk in lessons:
            if blk["lv"] == lv:
                for it in blk["items"]:
                    if it["th"] in amap and " " not in it["sp"] and len(words) < NWORDS:
                        words.append(it)
    name_key = f"{ch}อ {name}" if f"{ch}อ {name}" in amap else next((k for k in amap if k.endswith(name) and " " in k), None)

    clips = []        # (開始秒, ファイル)
    items = []
    t = 0.0
    # フック: 大きな文字＋名前（名前の音声）
    items.append({"k": "hook", "t0": 0, "t1": HOOK})
    if name_key:
        clips.append((0.75, amap[name_key]))
    t = HOOK
    for j, it in enumerate(seq):
        a = AUD / it["a"]
        dur = max(MINA, len(decode(a)) / SR)
        tm = t + PRE
        items.append({"k": "syl", "t0": round(t, 3), "tm": round(tm, 3), "t1": round(tm + dur + POST, 3),
                      "lab": it["lab"], "c": it["c"], "v": it["v"], "s": it["s"], "rd": it["rd"], "n": j + 1, "of": len(seq)})
        clips.append((tm, it["a"]))
        t = tm + dur + POST
    if words:
        items.append({"k": "wtitle", "t0": round(t, 3), "t1": round(t + WTITLE, 3), "n": len(words)})
        t += WTITLE
        for j, w in enumerate(words):
            cards, mask = word_cards(w["th"])
            a = AUD / amap[w["th"]]
            dur = max(MINA, len(decode(a)) / SR)
            tm = t + WPRE
            items.append({"k": "word", "t0": round(t, 3), "tm": round(tm, 3), "t1": round(tm + dur + WPOST, 3),
                          "cards": cards, "mask": mask, "s": w["th"], "rd": w["rd"], "ja": w["ja"], "n": j + 1, "of": len(words)})
            clips.append((tm, amap[w["th"]]))
            t = tm + dur + WPOST
    items.append({"k": "end", "t0": round(t, 3), "t1": round(t + END, 3)})
    t += END
    total = round(t, 3)

    buf = np.zeros(int(total * SR) + SR, dtype=np.float32)
    for st, rel in clips:
        x = decode(AUD / rel)
        i = int(st * SR)
        buf[i:i + len(x)] += x[: len(buf) - i]
    peak = float(np.abs(buf).max()) or 1
    buf = buf / max(peak, 1) * 0.97
    (HERE / "build").mkdir(exist_ok=True)
    wav = HERE / "build" / f"audio_L{no:02d}.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-",
                    "-t", str(total), str(wav)], input=buf.tobytes(), check=True)

    nxt = LETTERS[idx + 1] if idx + 1 < len(LETTERS) else None
    data = {"total": total, "no": no, "of": len(LETTERS), "ch": ch, "name": name, "name_ja": name_ja,
            "cls": CLASS_JA.get(cls, cls) if isinstance(CLASS_JA, dict) else cls, "ini": ini,
            "nsyl": len({x["s"] for x in seq}), "next": {"ch": nxt[0], "name": nxt[4], "name_ja": nxt[5]} if nxt else None,
            "items": items}
    (HERE / f"data_L{no:02d}.js").write_text("window.VIDEO = " + json.dumps(data, ensure_ascii=False) + ";\n", encoding="utf-8")
    print(f"L{no:02d} {ch} {total:.1f}s  音節{len(seq)} 単語{len(words)}")


if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else "L01"
    nos = range(1, len(LETTERS) + 1) if arg == "all" else [int(arg.lstrip("L"))]
    for n in nos:
        build(n)

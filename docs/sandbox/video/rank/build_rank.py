#!/usr/bin/env python3
"""横長（16x9）「ランク別」タイ文字動画のタイムラインと音声を作る。黒板風（scene_rank.html）。

だれ向け: ショートで「読めるかも」と思った人が、腰をすえて「全体でどれだけ覚えればいい？」を知りに来る。
なぜ見る: 1字ごとに「出てくる子音の何％か」メーターが上がる（成果が見える）＋似てる字バトル＋読めるかなクイズ。

使い方（docs/sandbox/video で）:
  python3 rank/build_rank.py must6      → rank/narr/*.mp3（日本語ナレーション, OpenRouter TTS）・data_must6.js・build/audio_must6.wav・chapters_must6.txt
  node render.mjs h must6 3             → must6_16x9.mp4（名前が rank/*.json にあれば scene_rank.html を使う）
台本は rank/<名前>.json（say=ナレーション / name=文字の名前の音声 / th=単語の音声＋意味 / q=問題 / count=3秒）。
"mode": "where"（rare14）: 合体なし。文字ごとに「どこで会う字か」（where＝場面, twin＝同じ音の字, catch＝ひとこと, 絵 img/scene_<字>.jpg）＋単語。
  場面 k="group"（title/sub/letters）で仲間ごとの区切り。th に "old" があると「昔の書き方 → 今」を出す。
"""
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import requests

HERE = Path(__file__).resolve().parent          # docs/sandbox/video/rank
VID = HERE.parent
ROOT = HERE.parents[3]
LET = ROOT / "003-thai-letters"
sys.path.insert(0, str(LET))
sys.path.insert(0, str(ROOT / "site"))
import build as B  # noqa: E402
from freq import FREQ  # noqa: E402
from letters import CLASS_JA, LETTERS  # noqa: E402

SR = 44100
API = "https://openrouter.ai/api/v1"
H = {"Authorization": "Bearer proxy-injected", "Content-Type": "application/json"}
TTS, VOICE = "google/gemini-3.8-flash-tts", "Kore"
INSTR = "タイ語を教えるやさしい先生の声で、日本語を自然に、少しゆっくり、はっきり読む。書いてある文だけを1回読む。"
AUD = ROOT / "docs" / "003-thai-letters" / "audio"


def decode(path) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "s16le", "-ac", "1", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768


def trim(x: np.ndarray) -> np.ndarray:
    """前後の無音を切る（ナレーションのテンポをそろえる）"""
    on = np.where(np.abs(x) > 0.01)[0]
    if not len(on):
        return x
    a, b = max(0, on[0] - int(.03 * SR)), min(len(x), on[-1] + int(.08 * SR))
    return x[a:b]


def narr(text: str) -> Path:
    f = HERE / "narr" / (hashlib.sha1((TTS + VOICE + INSTR + text).encode()).hexdigest()[:12] + ".mp3")
    if f.exists():
        return f
    f.parent.mkdir(exist_ok=True)
    body = {"model": TTS, "input": text, "voice": VOICE, "response_format": "wav", "instructions": INSTR}
    for k in range(5):
        r = requests.post(f"{API}/audio/speech", headers=H, json=body, timeout=180)
        if r.status_code == 200:
            break
        time.sleep(2 * 2 ** k)
    else:
        raise RuntimeError(f"{r.status_code} {r.text[:200]}")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "wav", "-i", "pipe:0", "-q:a", "4", str(f)], input=r.content, check=True)
    print("TTS", text[:30], flush=True)
    return f


BPM = 126
BEAT = 60 / BPM
VOWEL_RD = {"Xา": "aa", "Xี": "ii", "Xู": "uu", "เX": "ee", "แX": "ɛɛ", "โX": "oo", "ไX": "ai", "Xำ": "am", "Xิ": "i", "Xุ": "u", "Xะ": "a"}
SHORT = {"Xิ", "Xุ", "Xะ"}


SPEED, GAP = 1.0, 0.35


def tempo(x: np.ndarray, f: float) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-af", f"atempo={f:.3f}",
                          "-f", "f32le", "-"], input=x.astype(np.float32).tobytes(), capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32)


def fit(x: np.ndarray, maxs: float) -> np.ndarray:
    """長い音は速めて maxs 秒に入れる（ピッチはそのまま）"""
    d = len(x) / SR
    if d <= maxs:
        return x
    f = min(2.0, d / maxs)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-af", f"atempo={f:.3f}",
                          "-f", "f32le", "-"], input=x.astype(np.float32).tobytes(), capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32)


def rush(t, ch, pats, amap, clips, beats, style="neon"):
    """合体ラッシュ: 4拍のカウント → 1つの組み合わせ＝8拍（1拍目でガシャン合体＋1回目、3拍目・5拍目で2・3回目）→ 2拍でしめ"""
    l = next(x for x in LETTERS if x[0] == ch)
    t0 = t
    for i in range(4):
        beats.append((t + i * BEAT, "tick" if style in ("drop", "slide") else "count"))
    t += 4 * BEAT
    out = []
    for p in pats:
        s = B.syl(ch, p)
        x = fit(trim(decode(amap[s])), 2 * BEAT - 0.06)
        T = t
        # drop: 母音カードを上で見せてから落とす → 着地は2拍目、9拍で1組
        if style == "slide":      # たまに11字: 横からカチッ → 4回、10拍で1組
            reps = [T + 2 * BEAT, T + 4 * BEAT, T + 6 * BEAT, T + 8 * BEAT]
        elif style == "drop":
            reps = [T + 2 * BEAT, T + 4 * BEAT, T + 6 * BEAT]
        else:
            reps = [T + BEAT, T + 3 * BEAT, T + 5 * BEAT]
        for r in reps:
            clips.append((r, x))
        if style == "slide":
            beats += [(reps[0] - .03, "click")] + [(r - .02, f"mar{i}") for i, r in enumerate(reps)]
        elif style == "drop":         # ビートなし。落ちる音 → 着地のポン → キラン
            beats += [(T + 1.35 * BEAT, "whoosh"), (reps[0] - .02, "pon"), (reps[1] - .02, "kira"), (reps[2] - .02, "kira2")]
        else:
            for i in range(8):
                beats.append((T + i * BEAT, "smash" if i == 1 else "kick"))
                beats.append((T + (i + .5) * BEAT, "hat"))
        out.append({"c": ch, "v": p.replace("X", "◌"), "s": s, "rd": B.rom(l[2], VOWEL_RD[p], B.base_tone(l[1], p not in SHORT, p in SHORT)),
                    "T": round(T, 3), "reps": [round(r, 3) for r in reps]})
        t += {"drop": 9, "slide": 10}.get(style, 8) * BEAT
    if style not in ("drop", "slide"):
        beats.append((t, "smash"))
    t += 2 * BEAT
    return t, {"t0": round(t0, 3), "items": out, "end": round(t, 3)}


def marimba(f, d=.45):
    tb = np.arange(int(d * SR)) / SR
    return (np.sin(2 * np.pi * f * tb) + .3 * np.sin(2 * np.pi * f * 4 * tb) * np.exp(-tb * 30)) * np.exp(-tb * 9)


def drums():
    n = lambda s: int(s * SR)
    tt = np.arange(n(.35)) / SR
    kick = np.sin(2 * np.pi * (50 + 110 * np.exp(-tt * 28)) * tt) * np.exp(-tt * 9)
    rng = np.random.default_rng(1)
    th = np.arange(n(.05)) / SR
    hat = np.diff(rng.standard_normal(n(.05) + 1)) * np.exp(-th * 90) * .5
    tc = np.arange(n(.4)) / SR
    crash = np.diff(rng.standard_normal(n(.4) + 1)) * np.exp(-tc * 9) * .5
    tk = np.arange(n(.12)) / SR
    tick = np.sin(2 * np.pi * 1320 * tk) * np.exp(-tk * 30)
    tw = np.arange(n(.42)) / SR
    noise = rng.standard_normal(n(.42))
    sweep = np.cumsum(noise) ; sweep = noise - np.convolve(noise, np.ones(8) / 8, "same")
    whoosh = sweep * np.sin(np.pi * tw / tw[-1]) ** 2 * .5
    tp = np.arange(n(.25)) / SR
    pon = np.sin(2 * np.pi * (520 + 380 * np.exp(-tp * 40)) * tp) * np.exp(-tp * 14)
    def bell(f, d=.7):
        tb = np.arange(n(d)) / SR
        return (np.sin(2 * np.pi * f * tb) + .5 * np.sin(2 * np.pi * f * 2.01 * tb) + .25 * np.sin(2 * np.pi * f * 3.02 * tb)) * np.exp(-tb * 6) / 1.75
    return {"whoosh": [(whoosh, .05)], "pon": [(pon, .35), (bell(1568), .10)], "kira": [(bell(2093), .12)], "kira2": [(bell(2637), .12), (bell(3136, .5), .06)],
            "tick": [(bell(1046, .15), .12)],
            "click": [(np.diff(rng.standard_normal(n(.03) + 1)) * np.exp(-np.arange(n(.03)) / SR * 160), .25), (bell(1760, .08), .1)],
            **{f"mar{i}": [(marimba(f), .2)] for i, f in enumerate([523, 659, 784, 1046])},
            "kick": [(kick, .32)], "hat": [(hat, .07)], "smash": [(kick, .4), (crash, .14)], "count": [(tick, .25), (kick, .2)]}


def credits() -> float:
    return float(requests.get(f"{API}/credits", headers=H, timeout=30).json()["data"]["total_usage"])


def main(name: str) -> None:
    global SPEED, GAP
    S = json.loads((HERE / f"{name}.json").read_text(encoding="utf-8"))
    SPEED, GAP = S.get("speed", 1.0), S.get("gap", 0.35)
    amap = {k: AUD / v.replace("../audio/", "") for k, v in B.amap_all().items()}
    lex = {l[0]: l for l in LETTERS}
    freq = {c: p for c, p, _ in FREQ}
    namekey = {l[0]: f"{l[0]}อ {l[4]}" for l in LETTERS}

    # ナレーションを先に全部（並列）
    says = [st["say"] for sc in S["scenes"] for st in sc["steps"] if "say" in st]
    c0 = credits()
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(6) as ex:
        list(ex.map(narr, says))
    time.sleep(3)
    cost = credits() - c0

    clips, t = [], 0.0
    beats = []          # (時刻, 種類) ラッシュのビート
    scenes, chapters = [], []
    base = S.get("base", [])
    meter = sum(freq[c] for c in base)
    for sc in S["scenes"]:
        s0 = t
        t += 0.6                                   # 場面の切り替え
        steps = []
        for st in sc["steps"]:
            e = dict(st)
            e["t0"] = round(t, 3)
            if "say" in st:
                x = trim(decode(narr(st["say"])))
                if SPEED != 1:
                    x = tempo(x, SPEED)
                clips.append((t, x)); t += len(x) / SR + GAP
            elif "name" in st:
                x = trim(decode(amap[namekey[st["name"]]]))
                t += 0.15; clips.append((t, x)); t += len(x) / SR + 0.7
            elif "th" in st:
                x = trim(decode(amap[st["th"]]))
                e["rd"] = B.roman.word(st["th"])
                t += 0.25; clips.append((t, x)); e["ta"] = round(t, 3); t += len(x) / SR + 1.0
            elif "rush" in st:
                t, e["rush"] = rush(t, sc["ch"], st["rush"], amap, clips, beats, S.get("rushstyle", "neon"))
                e["beat"] = BEAT
            elif "count" in st:
                t += st["count"]
            elif "q" in st:
                t += 0.5
            e["t1"] = round(t, 3)
            steps.append(e)
        t += 0.5
        o = {"k": sc["k"], "t0": round(s0, 3), "t1": round(t, 3), "steps": steps}
        for key in ("title", "bars", "nexttitle", "sub", "letters", "qlab", "where", "twin", "catch"):
            if key in sc:
                o[key] = sc[key]
        for key in ("a", "b"):
            if key in sc:
                l = lex[sc[key]]
                o[key] = {"ch": l[0], "name": namekey[l[0]], "ja": l[5]}
        if sc["k"] == "letter":
            l = lex[sc["ch"]]
            o.update({"ch": l[0], "name": namekey[l[0]], "name_ja": l[5], "cls": CLASS_JA[l[1]], "ini": l[2], "fin": l[3],
                      "note": l[7], "tip": sc.get("tip", ""), "pct": freq[l[0]], "from": round(meter, 2)})
            meter += freq[l[0]]
            o["to"] = round(meter, 2)
            chapters.append((s0, f"{len([c for c in chapters if c[2] == 'letter']) + 1 + len(base)}字目 {l[0]}（{namekey[l[0]]}＝{l[5]}）", "letter"))
        else:
            chapters.append((s0, sc.get("chap") or {"open": "オープニング：6字で46%", "words": "6字だけで読める単語", "pair": "似てる字バトル",
                                  "quiz": "読めるかなクイズ", "end": "まとめ・次の動画"}[sc["k"]], sc["k"]))
        scenes.append(o)
    total = round(t + 0.5, 3)

    buf = np.zeros(int(total * SR) + SR, dtype=np.float32)
    for st, x in clips:
        i = int(st * SR)
        buf[i:i + len(x)] += x[: len(buf) - i]
    kit = drums()
    for bt, kind in beats:
        i = int(bt * SR)
        for x, g in kit[kind]:
            buf[i:i + len(x)] += g * x[: len(buf) - i]
    buf = buf / max(1.0, float(np.abs(buf).max())) * 0.97
    (VID / "build").mkdir(exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-t", str(total),
                    str(VID / "build" / f"audio_{name}.wav")], input=buf.tobytes(), check=True)

    allc = [c for c, _, _ in FREQ]
    data = {"total": total, "name": name, "title": S["title"], "letters": S["letters"], "base": base, "all": allc,
            "rushstyle": S.get("rushstyle", "neon"), "mode": S.get("mode", ""), "sum": round(sum(freq[c] for c in S["letters"] + base), 1), "scenes": scenes}
    (VID / f"data_{name}.js").write_text("window.VIDEO = " + json.dumps(data, ensure_ascii=False) + ";\n", encoding="utf-8")
    seen, lines = set(), []
    for s0, label, k in chapters:
        if k == "pair" and "pair" in seen:
            continue
        seen.add(k)
        lines.append(f"{int(s0 // 60)}:{int(s0 % 60):02d} {label}")
    (VID / f"chapters_{name}.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{name}: {total:.1f}s ({total / 60:.1f}分)  TTS {len(says)}本 ${cost:.4f}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "must6")

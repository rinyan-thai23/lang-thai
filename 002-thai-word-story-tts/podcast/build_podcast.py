#!/usr/bin/env python3
"""ドラマ音声をポッドキャスト用にする。前に日本語の前ふり、後ろに日本語の締めをつける。

1話の中身: 番組名・AI音声のことわり → 今日のあらすじ → 聞き取る3語（タイ語→日本語） → ドラマ → 台本の場所・次回予告
- 前ふりの文章は podcast/intros.tsv（id は ch1, m1_ch1, a1_ch1 …）。ここに行を足せば回が増える。
- AI音声のことわりは Apple Podcasts の決まり（音声と説明文の両方、毎回）なので消さない。
- 出力: podcast/output/<guid>.mp3 と podcast/output/episodes.json（Worker lang-thai-podcast が RSS にする）
- 前ふりの声は podcast/output/seg/ に1つずつ保存。同じ文章なら作り直さない。

使い方: python3 002-thai-word-story-tts/podcast/build_podcast.py
"""
import csv
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT.parent / "site"))
import generate_audio as ga  # noqa: E402
from build_docs import DRAMAS  # noqa: E402
from common import duration  # noqa: E402

OUT, SEG = HERE / "output", HERE / "output" / "seg"
SITE = "https://lang-thai.rinyan.workers.dev/002-thai-word-story-tts/"
VOICE = "Kore"  # フレーズ300と同じ声
JA = "ラジオ番組のやさしい案内役。自然で聞き取りやすい標準語の日本語。明るく落ち着いて、少しゆっくり。"
TH = "自然なタイ語ネイティブの発音。単語を1つだけ、はっきり、ややゆっくり読む。"
LUFS, SR = -16, 44100


def seg(text: str, instr: str, limit: float = 99) -> Path:
    """声を1つ作る（あれば使い回す）。limit 秒より長ければ、余計なことをしゃべっているので止める。"""
    p = SEG / (hashlib.sha1(f"{VOICE}|{instr}|{text}".encode()).hexdigest()[:16] + ".mp3")
    for _ in range(4):
        if not p.exists():
            ga.wav_to_mp3(ga.synth(text, VOICE, instr), p)
        if duration(p) <= limit:
            return p
        p.unlink()
    raise RuntimeError(f"何度作っても長すぎる（余計な言葉が入っている）: {text}。読みをひらがなにするなどして変える")


def level(parts: list, dest: Path) -> None:
    """parts（ファイル or 無音の秒数）をつなぎ、LUFS にそろえて wav にする。"""
    with tempfile.TemporaryDirectory() as td:
        lst = []
        for i, p in enumerate(parts):
            w = Path(td) / f"{i:03d}.wav"
            src = ["-i", str(p)] if isinstance(p, Path) else ["-f", "lavfi", "-t", str(p), "-i", f"anullsrc=r={SR}:cl=mono"]
            ga.ff(*src, "-ac", "1", "-ar", str(SR), "-c:a", "pcm_s16le", str(w))
            lst.append(f"file '{w}'\n")
        (Path(td) / "l.txt").write_text("".join(lst))
        joined = Path(td) / "j.wav"
        ga.ff("-f", "concat", "-safe", "0", "-i", str(Path(td) / "l.txt"), "-c", "copy", str(joined))
        log = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(joined), "-af", "ebur128", "-f", "null", "-"],
                             capture_output=True, text=True).stderr
        now = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", log)[-1])
        ga.ff("-i", str(joined), "-af", f"volume={LUFS - now:.2f}dB,alimiter=limit=0.8:level=false", "-ar", str(SR), str(dest))


def load_volumes() -> dict:
    """id → その回の情報（全100回ぶん。順番 = 配信順）。"""
    eps = {}
    for season, (tsv, page, prefix, title, _desc, _csv) in enumerate(DRAMAS, 1):
        rows = list(csv.DictReader((ROOT / tsv).open(encoding="utf-8", newline=""), delimiter="\t"))
        vol = re.match(r"(.+?)ドラマ(.?)「(.+)」", title)
        for r in rows:
            if r["line"] == "0":
                eps[prefix + r["chapter"]] = {
                    "season": season, "episode": int(r["chapter"]), "level": vol[1] + vol[2], "volume": vol[3],
                    "say": vol[1] + (f"、その{'①②③④⑤⑥⑦⑧⑨⑩'.index(vol[2]) + 1}" if vol[2] else ""),  # ① は読み上げ用に直す
                    "name": r["japanese"], "page": SITE + page,
                    "thai": " ".join(x["thai"] for x in rows if x["chapter"] == r["chapter"])}
    return eps


def main() -> None:
    SEG.mkdir(parents=True, exist_ok=True)
    vols = load_volumes()
    order = list(vols)
    intros = {r["id"]: r for r in csv.DictReader((HERE / "intros.tsv").open(encoding="utf-8", newline=""), delimiter="\t")}
    assert list(intros) == order[:len(intros)], "intros.tsv は配信順に、抜けなく書く"
    before = ga.usage()

    def one(i: int, eid: str, it: dict) -> dict:
        v = vols[eid]
        # ja は「辛い|からい」のように、| の後ろに読ませ方を書ける（つらい と読まれるのを防ぐ）
        words = [(it[f"th{n}"], it[f"ja{n}"].split("|")[0]) for n in (1, 2, 3)]
        says = [it[f"ja{n}"].split("|")[-1] for n in (1, 2, 3)]
        for th, _ in words:
            assert th in v["thai"], f"{eid}: {th} が台本に出てこない"
        nxt = vols[order[i + 1]] if i + 1 < len(order) else None
        head = [seg("聞くだけタイ語ドラマ。この番組は、台本も声も、AIを使って作っています。", JA), 0.6,
                seg(f"{v['say']}、「{v['volume']}」。第{v['episode']}話、{v['name']}。", JA), 0.7,
                seg(it["summary"], JA), 0.7,
                seg("今日、耳でつかまえてほしい言葉は、この3つです。", JA), 0.5]
        for (th, _), ja in zip(words, says):
            head += [seg(th, TH, 2.5), 0.4, seg(ja, JA, 2.5), 0.3, seg(th, TH, 2.5), 0.8]
        head += [seg("全部わからなくても大丈夫。それでは、どうぞ。", JA), 1.2]
        tail = [1.5, seg("おつかれさまでした。台本と日本語訳は、番組の説明欄のリンクから、無料で読めます。", JA), 0.6]
        if nxt:
            tail.append(seg(f"次回は、「{nxt['name']}」。また聞いてくださいね。", JA))
        else:
            tail.append(seg("これで、物語はおしまいです。最後まで聞いてくれて、ありがとうございました。", JA))
        guid = f"langthai-drama-s{v['season']:02d}e{v['episode']:02d}"
        fname = f"s{v['season']:02d}e{v['episode']:02d}.mp3"
        title = f"{v['level']} 第{v['episode']}話｜{v['name']}"
        with tempfile.TemporaryDirectory() as td:
            ws = [Path(td) / n for n in ("a.wav", "b.wav", "c.wav")]
            for parts, w in zip((head, [ga.COMBINED / f"{eid}.mp3"], tail), ws):
                level(parts, w)
            ga.ff(*(x for w in ws for x in ("-i", str(w))), "-filter_complex", "[0][1][2]concat=n=3:v=0:a=1",
                  "-codec:a", "libmp3lame", "-b:a", "96k", "-metadata", f"title={title}",
                  "-metadata", "artist=サッと言えるタイ語", "-metadata", "album=聞くだけタイ語ドラマ", str(OUT / fname))
        print(fname, title, flush=True)
        return {"guid": guid, "file": fname, "title": title, "season": v["season"], "episode": v["episode"],
                     "volume": v["volume"], "summary": it["summary"], "words": words, "page": v["page"],
                     "bytes": (OUT / fname).stat().st_size, "seconds": round(duration(OUT / fname))}

    with ThreadPoolExecutor(4) as ex:
        made = list(ex.map(lambda x: one(x[0], *x[1]), enumerate(intros.items())))
    (OUT / "episodes.json").write_text(json.dumps(made, ensure_ascii=False, indent=1), encoding="utf-8")
    after = ga.usage()
    if before is not None and after is not None:
        print(f"コスト ${after - before:.4f}")


if __name__ == "__main__":
    main()

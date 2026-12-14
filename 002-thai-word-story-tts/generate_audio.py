#!/usr/bin/env python3
"""drama_beginner.tsv の各セリフをタイ語TTSでmp3にし、話ごとに1本につなぐ。

- 1行=1ファイル（output/audio/ch1_000.mp3 …）。既にあるファイルはスキップするので、
  途中で止まっても同じコマンドで続きから再開できる。
- 話者ごとに声を変える（VOICES）。
- 全部そろった話は output/combined/ch1.mp3 と docs/002-thai-word-story-tts/ch1.mp3 に出力。
- 実行前後で OpenRouter の利用額(total_usage)を記録し、差分をコストとして表示する。

APIキーはネットワークシークレットでプロキシが付与するため、ダミー値で送る
（openrouter.ai にシークレットがある環境で動かすこと）。

使い方:
    python3 002-thai-word-story-tts/generate_audio.py --limit 3     # テスト（先頭3行）
    python3 002-thai-word-story-tts/generate_audio.py               # 全部
    python3 002-thai-word-story-tts/generate_audio.py --combine-only
    python3 002-thai-word-story-tts/generate_audio.py --drama m1     # 中級ドラマ①（m1_ch1.mp3 …）。m2〜m7, a1〜a10 も同様
"""
import argparse
import csv
import json
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent
# ドラマ名 → (台本, ファイル名の頭)
DRAMAS = {
    "beginner": ("drama_beginner.tsv", "ch"),
    "m1": ("drama_intermediate1.tsv", "m1_ch"),
    "m2": ("drama_intermediate2.tsv", "m2_ch"),
    "m3": ("drama_intermediate3.tsv", "m3_ch"),
    "m4": ("drama_intermediate4.tsv", "m4_ch"),
    "m5": ("drama_intermediate5.tsv", "m5_ch"),
    "m6": ("drama_intermediate6.tsv", "m6_ch"),
    "m7": ("drama_intermediate7.tsv", "m7_ch"),
    "a1": ("drama_advanced1.tsv", "a1_ch"),
    "a2": ("drama_advanced2.tsv", "a2_ch"),
    "a3": ("drama_advanced3.tsv", "a3_ch"),
    "a4": ("drama_advanced4.tsv", "a4_ch"),
    "a5": ("drama_advanced5.tsv", "a5_ch"),
    "a6": ("drama_advanced6.tsv", "a6_ch"),
    "a7": ("drama_advanced7.tsv", "a7_ch"),
    "a8": ("drama_advanced8.tsv", "a8_ch"),
    "a9": ("drama_advanced9.tsv", "a9_ch"),
    "a10": ("drama_advanced10.tsv", "a10_ch"),
}
TSV, PREFIX = ROOT / DRAMAS["beginner"][0], DRAMAS["beginner"][1]
AUDIO = ROOT / "output" / "audio"
COMBINED = ROOT / "output" / "combined"
DOCS = ROOT.parent / "docs" / "002-thai-word-story-tts"
COSTLOG = ROOT / "output" / "cost_log.jsonl"
API = "https://openrouter.ai/api/v1"
MODEL = "google/gemini-3.8-flash-lite-tts"
HEADERS = {"Authorization": "Bearer proxy-injected", "Content-Type": "application/json"}
WAIT = 0.5
MAX_RETRY = 5
SR = 44100
GAP_LINE = 0.6      # セリフ間
GAP_SPEAKER = 0.9   # 話者が変わるとき
GAP_TITLE = 1.5     # タイトルの後

# 話者 → (声, 演技指示)
VOICES = {
    "タイトル": ("Charon", "落ち着いたナレーターの声で、ドラマのタイトルを読む。"),
    "ナレーション": ("Charon", "落ち着いた男性ナレーター。物語を語るように、はっきり、少しゆっくり。"),
    "ケン": ("Puck", "30歳前後の明るい男性。丁寧なタイ語（語尾 ครับ）。"),
    "プレー": ("Leda", "20代の若い女性歌手。やわらかく感情をこめて。"),
    "女の人": ("Leda", "20代の若い女性。急いでいて困っている様子。"),
    "おばさん": ("Gacrux", "屋台のコーヒー屋の気さくなおばさん。親しみのある話し方。"),
    "ボス": ("Achird", "30歳前後の陽気なタイ人男性の会社員。友達口調。"),
    "男の声": ("Algenib", "低くて冷たい中年男性。電話越しに脅すように。"),
    "男": ("Algenib", "低くて冷たい中年男性。威圧的に。"),
    "トン": ("Algenib", "低くて冷たい中年男性。威圧的に。"),
    "店員": ("Zephyr", "食堂の若い女性店員。明るく丁寧に。"),
    "おじさん": ("Iapetus", "果物屋の気のいい年配の男性。のんびりと。"),
    "お店の人": ("Sulafat", "市場の帽子売りの女性。商売上手で明るい。"),
    "運転手": ("Orus", "タクシー運転手の中年男性。淡々と。"),
    "通りの人": ("Aoede", "道を教えてくれる親切な女性。"),
    "男の人": ("Fenrir", "30代の男性記者。落ち着いていて、少し謎めいた感じ。"),
    "エーク": ("Fenrir", "30代の男性記者。落ち着いていて誠実。"),
    "お母さん": ("Gacrux", "チェンマイに住む50代の母親。やさしく温かい。"),
    "ミュウ": ("Zephyr", "20代の若い女性歌手。感謝をこめて、少し涙声。"),
    "佐藤": ("Sadachbia", "40代の日本人音楽プロデューサー。タイ語が上手。表は紳士的で穏やか、裏に冷たさ。"),
    "ユキ": ("Erinome", "20代後半のケンの妹。タイ留学経験がありタイ語が話せる。明るくはきはき。"),
    "木村": ("Zubenelgenubi", "70代後半の日本人の老作曲家。若い頃チェンマイで働きタイ語が話せる。ゆっくり、温かく、少し寂しげ。"),
    "ケンの父": ("Alnilam", "60代の日本人の町工場の社長。無口で厳格、言葉少なに重く話す。"),
    "ケンの母": ("Vindemiatrix", "60代の日本人の母。やさしく穏やか。"),
    "客室乗務員": ("Achernar", "機内アナウンスの女性客室乗務員。丁寧で落ち着いた声。"),
    "会長": ("Iapetus", "70代の会長、穏やかで威厳がある。ゆっくり話す"),
    "財務部長": ("Orus", "50代の財務部長、事務的で数字に厳しい"),
    "マリー": ("Achernar", "50歳前後の日タイ系の女性投資家、落ち着いて温かいが芯が強い"),
    "DJ": ("Pulcherrima", "東京のタイ語ラジオ番組の女性DJ（ナム）。明るく親しみやすい、ラジオらしいはっきりした話し方。"),
    "作家": ("Sulafat", "50代の日本人女性小説家（ハルカ）。タイ語が上手で知的、穏やかで温かい（ฉัน・ค่ะ）。"),
    "アナウンサー": ("Callirrhoe", "TVニュースの女性アナウンサー、落ち着いて明瞭"),
    "評論家": ("Algieba", "自信満々の中年男性音楽評論家"),
    "教授": ("Achernar", "音楽研究者の女性教授(林教授)、知的で穏やか、ดิฉัน・ค่ะ"),
    "歴史家": ("Achernar", "60代の女性歴史家（林さん）。落ち着いて知的、やさしく丁寧に話す（ดิฉัน・ค่ะ）。"),
    "田中": ("Iapetus", "60代の工場の職長。タイで10年働いたのでタイ語が話せる。誠実で穏やか。"),
    "救助隊員": ("Enceladus", "40代の救助ボランティア（ต่อさん）。頼もしく気さく、明るい（ครับ）。"),
    "村長": ("Algieba", "70代の村長（ลุงคำ）。素朴で頑固だが温かい。ゆっくり話す（一人称ลุง）。"),
    "役人": ("Schedar", "県の職員の中年男性。事務的で丁寧だが疲れている（ครับ）。"),
    "知事候補": ("Sadaltager", "愛想のいい男性政治家。演説調で調子がいい。"),
    "編集長": ("Algieba", "60歳のベテラン新聞編集長の男性。厳しく落ち着いた低い声で、短く要点を言う。"),
    "秘書": ("Achernar", "30歳前後の日本人女性秘書ハナ。タイ語を話す。最初はおびえた小声、次第に決意をこめてはっきり話す。"),
    "大学の先生": ("Algieba", "50代の男性大学教員。穏やかで知的、少し改まった話し方。"),
    "フォン": ("Despina", "17歳の明るくておしゃべりな女子高生（プレーの妹）。元気でいたずらっぽく。"),
    "おばあちゃん": ("Autonoe", "80代のチェンマイのおばあちゃん。ゆっくり、温かく、少しユーモアをこめて。北部なまりは控えめ。"),
    "ニッド社長": ("Kore", "40代の女性社長。落ち着いて知的、丁寧（ดิฉัน・ค่ะ）。優しいが厳しい。"),
    "先生": ("Callirrhoe", "タイ語学校の30代女性の先生。明るく、はっきり、励ますように。"),
    "部長": ("Algieba", "50代のタイ人男性の部長。穏やかで、少し残念そうに。"),
    "面接官": ("Schedar", "40代男性の面接官。事務的で丁寧だが少し冷たい。"),
    "看護師": ("Despina", "病院の看護師の女性。落ち着いていて丁寧、少しきびしめ。"),
    "医者": ("Rasalgethi", "中年の男性医師。落ち着いて、はっきり説明する。"),
    "ノット": ("Umbriel", "20代の屋台の若い男性。おびえていて、ためらいがち。"),
    "警備員": ("Rasalgethi", "マンションの中年の警備員チャイさん。人がよく、少しおどおどした話し方。"),
    "大家さん": ("Vindemiatrix", "60代のアパートの大家（クンナーイ）。上品で気さく、語尾は จ้ะ/จ๊ะ。"),
    "となりのおじさん": ("Enceladus", "70歳前後の優しい一人暮らしのおじいさん（デーンおじさん）。のんびり温かい。"),
    "女の子": ("Laomedeia", "10歳くらいの元気でおしゃべりな女の子（ヌン）。"),
    "隣の男": ("Umbriel", "20歳前後の音楽学生（テー）。人なつっこく、少し照れた感じ。"),
    "お客さん": ("Despina", "屋台に来た若いタイ人客。明るく気さくに注文する。"),
    "審査員": ("Schedar", "料理大会の審査員の中年男性。落ち着いていて、味をていねいに評価する。"),
    "司会": ("Rasalgethi", "料理大会の司会者の男性。元気よく、会場を盛り上げるように。"),
    "弁護士": ("Pulcherrima", "30代の女性弁護士メイ。落ち着いていて頼もしく、やさしい。"),
    "トンの弁護士": ("Rasalgethi", "40代の男性弁護士。自信たっぷりで少し高圧的。"),
    "裁判官": ("Alnilam", "年配の男性裁判官。重々しく、ゆっくり公平に。"),
    "警官": ("Schedar", "30代の男性警察官。事務的で丁寧。"),
    "記者": ("Sadaltager", "若い記者。早口で好奇心いっぱい。"),
    "ニッドの弟": ("Umbriel", "20代の若い男性（プーム）。気弱でおどおど、後悔している。"),
}
COMMON = "自然なタイ語ネイティブの会話。リスニング教材なので明瞭に。"


def load():
    rows = list(csv.DictReader(TSV.open(encoding="utf-8", newline=""), delimiter="\t"))
    for r in rows:
        r["ch"] = int(r["chapter"])
        r["ln"] = int(r["line"])
        t = r["thai"].replace("(", "").replace(")", "").strip()
        r["text"] = f"ตอนที่ {r['ch']} {t}" if r["ln"] == 0 else t
        r["file"] = AUDIO / f"{PREFIX}{r['ch']}_{r['ln']:03d}.mp3"
    return rows


def usage() -> float | None:
    try:
        r = requests.get(f"{API}/credits", headers=HEADERS, timeout=30)
        return float(r.json()["data"]["total_usage"])
    except Exception:  # noqa: BLE001
        return None


def synth(text: str, voice: str, instr: str) -> bytes:
    body = {"model": MODEL, "input": text, "voice": voice,
            "response_format": "wav", "instructions": f"{COMMON}{instr}"}
    delay, last = 2, ""
    for attempt in range(1, MAX_RETRY + 1):
        try:
            r = requests.post(f"{API}/audio/speech", headers=HEADERS, json=body, timeout=120)
            if r.status_code == 200 and r.content:
                return r.content
            last = f"HTTP {r.status_code}: {r.text[:200]}"
            if r.status_code != 429 and r.status_code < 500:
                raise RuntimeError(last)
        except requests.RequestException as e:
            last = f"{type(e).__name__}: {e}"
        if attempt < MAX_RETRY:
            time.sleep(delay)
            delay *= 2
    raise RuntimeError(f"リトライ上限: {last}")


def ff(*args: str, data: bytes | None = None) -> None:
    p = subprocess.run(["ffmpeg", "-loglevel", "error", "-y", *args], input=data, capture_output=True)
    if p.returncode != 0:
        raise RuntimeError(p.stderr.decode(errors="replace")[:300])


def wav_to_mp3(wav: bytes, dest: Path) -> None:
    tmp = dest.with_suffix(".tmp.mp3")
    ff("-f", "wav", "-i", "pipe:0", "-codec:a", "libmp3lame", "-q:a", "4", "-f", "mp3", str(tmp), data=wav)
    if not tmp.exists() or tmp.stat().st_size == 0:
        raise RuntimeError("mp3が空")
    tmp.replace(dest)


def combine(rows) -> list[Path]:
    COMBINED.mkdir(parents=True, exist_ok=True)
    DOCS.mkdir(parents=True, exist_ok=True)
    made = []
    for ch in sorted({r["ch"] for r in rows}):
        rs = [r for r in rows if r["ch"] == ch]
        if not all(r["file"].exists() for r in rs):
            print(f"第{ch}話: 未生成の行があるので結合しない")
            continue
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            parts = []
            for i, r in enumerate(rs):
                w = td / f"{i:03d}.wav"
                ff("-i", str(r["file"]), "-ac", "1", "-ar", str(SR), str(w))
                parts.append(w)
                if i + 1 < len(rs):
                    gap = GAP_TITLE if r["ln"] == 0 else GAP_SPEAKER if rs[i + 1]["speaker"] != r["speaker"] else GAP_LINE
                    s = td / f"{i:03d}_gap.wav"
                    ff("-f", "lavfi", "-i", f"anullsrc=r={SR}:cl=mono", "-t", str(gap), str(s))
                    parts.append(s)
            lst = td / "list.txt"
            lst.write_text("".join(f"file '{p}'\n" for p in parts))
            out = COMBINED / f"{PREFIX}{ch}.mp3"
            ff("-f", "concat", "-safe", "0", "-i", str(lst), "-codec:a", "libmp3lame", "-q:a", "4", str(out))
        shutil.copyfile(out, DOCS / out.name)
        made.append(out)
        print(f"第{ch}話: {out} を作成")
    return made


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int)
    ap.add_argument("--combine-only", action="store_true")
    ap.add_argument("--drama", choices=DRAMAS, default="beginner")
    args = ap.parse_args()
    global TSV, PREFIX
    TSV, PREFIX = ROOT / DRAMAS[args.drama][0], DRAMAS[args.drama][1]
    rows = load()
    if not args.combine_only:
        AUDIO.mkdir(parents=True, exist_ok=True)
        todo = [r for r in rows if not (r["file"].exists() and r["file"].stat().st_size > 0)]
        if args.limit:
            todo = todo[: args.limit]
        before = usage()
        print(f"生成 {len(todo)} 行（既存 {len(rows) - len(todo)} 行はスキップ） 利用額(前)={before}", flush=True)
        fails = []
        for i, r in enumerate(todo, 1):
            voice, instr = VOICES[r["speaker"]]
            try:
                wav_to_mp3(synth(r["text"], voice, instr), r["file"])
                print(f"[{i}/{len(todo)}] {r['file'].name} {r['speaker']}({voice}) OK", flush=True)
            except Exception as e:  # noqa: BLE001
                fails.append(r["file"].name)
                print(f"[{i}/{len(todo)}] {r['file'].name} 失敗: {e}", flush=True)
            time.sleep(WAIT)
        time.sleep(5)
        after = usage()
        if before is not None and after is not None:
            with COSTLOG.open("a", encoding="utf-8") as f:
                f.write(json.dumps({"time": time.strftime("%Y-%m-%dT%H:%M:%S"), "lines": len(todo) - len(fails),
                                    "before": before, "after": after, "cost_usd": round(after - before, 6)}) + "\n")
            print(f"今回のコスト: ${after - before:.4f}")
        if fails:
            print("失敗:", ", ".join(fails))
    combine(rows)
    return 0


if __name__ == "__main__":
    sys.exit(main())

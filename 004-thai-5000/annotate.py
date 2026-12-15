#!/usr/bin/env python3
"""AI（OpenRouter）で各語に 日本語訳・品詞・テーマ・メモ・読みの直し・例文 をつける。

python3 004-thai-5000/annotate.py [件数]   → data/ann/NNNN.json（50語ずつ。あるファイルはスキップ＝再開OK）
コストは前後の利用額の差を output/cost_log.jsonl に記録。
"""
import csv
import json
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import requests

HERE = Path(__file__).resolve().parent
API = "https://openrouter.ai/api/v1"
H = {"Authorization": "Bearer proxy-injected", "Content-Type": "application/json"}
MODEL = "google/gemini-3.8-flash"
BATCH = 50
OUT = HERE / "data" / "ann"

CATS = ["人・家族", "体・健康", "食べ物", "家・生活", "町・場所", "移動・交通", "時間", "数・量", "自然・動物",
        "仕事・お金", "学校・言葉", "気持ち・性格", "社会・政治", "宗教・文化", "動作", "様子", "文法・つなぎ", "その他"]

PROMPT = """あなたはタイ語と日本語のプロの辞書編集者です。タイに住む日本人学習者（初級〜中級）向けの単語帳を作ります。
下のタイ語の語（コーパス頻度順）それぞれについて、JSON配列で答えてください。1語=1オブジェクト、入力と同じ順番・同じ数。

各オブジェクトのキー:
- "th": 入力の語そのまま
- "keep": その語が単独で意味のある普通の語なら true。次なら false → 単語の切れ端・外来語の一部だけ（例: บุ, ไซ）、人名・個人のあだ名、単独では使わない綴りの断片。地名・国名・よく使う略語・助詞・感嘆詞は true。
- "pos": 品詞を1つ（名詞/動詞/形容詞/副詞/助動詞/前置詞/接続詞/代名詞/類別詞/数詞/助詞/感嘆詞/固有名詞/接頭辞）。主な用法で。
- "ja": 日本語訳。いちばんよく使う意味から最大3つ、「、」区切り。短く（全体20字以内目安）。辞書的な硬い訳より、タイで実際に使う意味を優先。
- "cat": テーマを1つ: {cats}
- "note": 学習者に役立つ一言（20字以内、無ければ ""）。例: 「口語」「丁寧」「書き言葉」「王室・僧侶向けの語」「ไม่〜で『まだ〜ない』」「類別詞としても使う」
- "read": 参考の読み（下に添付、機械で作ったもの）が正しければ ""。間違っていれば正しい読みを同じ書き方で（声調: 平声=記号なし, 低声=à, 下声=â, 高声=á, 上声=ǎ, 長母音は2文字 aa, 音節はハイフン区切り。例 khàwp-khun）。
- "ex_th": その語を使った短い自然な例文（タイ語、3〜8語程度、日常でよく使う形）。keep が false なら ""。
- "ex_ja": 例文の自然な日本語訳。

JSON配列だけを出力。説明文やコードブロック記号は不要。

語の一覧（順位 / 語 / 参考の読み）:
{items}"""


def post(body):
    err = ""
    for k in range(5):
        try:
            r = requests.post(f"{API}/chat/completions", headers=H, json=body, timeout=300)
            if r.status_code == 200:
                return r.json()
            err = f"{r.status_code} {r.text[:200]}"
        except requests.RequestException as e:
            err = str(e)
        time.sleep(3 * 2 ** k)
    raise RuntimeError(err)


def credits():
    return float(requests.get(f"{API}/credits", headers=H, timeout=30).json()["data"]["total_usage"])


def parse(txt):
    txt = re.sub(r"^```(json)?|```$", "", txt.strip(), flags=re.M).strip()
    return json.loads(txt)


def run_batch(rows, reads):
    items = "\n".join(f"{r['rank']} / {r['thai']} / {reads.get(r['thai'], '')}" for r in rows)
    body = {"model": MODEL, "messages": [{"role": "user", "content": PROMPT.format(cats="/".join(CATS), items=items)}],
            "temperature": 0.2, "reasoning": {"effort": "low"}, "response_format": {"type": "json_object"}}
    for attempt in range(3):
        j = post({**body, **({} if attempt < 2 else {"model": MODEL})})
        try:
            data = parse(j["choices"][0]["message"]["content"])
            if isinstance(data, dict):  # {"words":[...]} 形式で返ってきた場合
                data = next(v for v in data.values() if isinstance(v, list))
            if [d.get("th") for d in data] == [r["thai"] for r in rows]:
                return data, j.get("usage", {})
            print("  順番/数が合わない、やり直し", len(data), flush=True)
        except Exception as e:
            print("  JSON読めない、やり直し", e, flush=True)
    raise RuntimeError("batch failed")


def main():
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else 10 ** 9
    rows = list(csv.DictReader(open(HERE / "words_base.csv", encoding="utf-8")))[:limit]
    reads = json.loads((HERE / "data" / "readings.json").read_text(encoding="utf-8"))
    OUT.mkdir(parents=True, exist_ok=True)
    c0, t0, made, toks = credits(), time.time(), 0, 0
    todo = [i for i in range(0, len(rows), BATCH) if not (OUT / f"{i + 1:04d}.json").exists()]

    def one(i):
        data, usage = run_batch(rows[i:i + BATCH], reads)
        (OUT / f"{i + 1:04d}.json").write_text(json.dumps(data, ensure_ascii=False, indent=0), encoding="utf-8")
        return i, usage.get("completion_tokens", 0)

    with ThreadPoolExecutor(4) as ex:  # 4本同時
        for fut in as_completed([ex.submit(one, i) for i in todo]):
            try:
                i, t = fut.result()
            except Exception as e:
                print("NG", e, flush=True)
                continue
            made += 1
            toks += t
            print(f"{i + 1} ok  {made}/{len(todo)}  {round(time.time() - t0)}s  out_tokens={toks}", flush=True)
    time.sleep(5)
    cost = credits() - c0
    rec = {"step": "annotate", "batches": made, "cost": round(cost, 5), "sec": round(time.time() - t0)}
    (HERE / "output").mkdir(exist_ok=True)
    with open(HERE / "output" / "cost_log.jsonl", "a", encoding="utf-8") as fp:
        fp.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(rec)


if __name__ == "__main__":
    main()

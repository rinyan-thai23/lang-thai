# 004 タイ語 頻出5000語 単語帳

タイ語でよく使われる順に5000語。日本語訳・読み・品詞・テーマ・ひとことメモ・例文つき。
スマホでは `docs/004-thai-5000/`（PWA）で「今日のカード」「単語リスト」「進み具合」が使える。

## ファイル
| ファイル | 中身 |
| --- | --- |
| `words.csv` | **完成リスト（5000語）**。rank, thai, reading, pos, ja, theme, note, example_th, example_ja, per_million（TNCで100万語あたり何回）, orig_rank（候補リストでの順位） |
| `words_base.csv` | 候補6000語と頻度スコア（`make_list.py` が作る） |
| `dropped.csv` | 候補から外した語と理由（単語の切れ端・人名など） |
| `data/readings.json` | tltk で作った読みの下書き |
| `data/ann/*.json` | AI がつけた訳・例文など（50語ずつ） |

## 作り方
```
pip install pythainlp                                   # 頻度データ
pip install --no-deps tltk; pip install nltk scikit-learn sklearn-crfsuite gensim   # 読み
python3 004-thai-5000/make_list.py     # 候補6000語 → words_base.csv
python3 004-thai-5000/readings.py      # 読みの下書き（約5分）
python3 004-thai-5000/annotate.py      # AIで訳・例文（OpenRouter, 4本同時で約15分）。止まっても再開できる
python3 004-thai-5000/build.py         # words.csv と docs/004-thai-5000/
python3 site/build_site.py             # 目次・sw.js
```
手で直したいときは `build.py` の `FIX`（訳・読みの上書き）と `DROP`（外す語）に書いて build し直す。

### 順番の決め方
3つのコーパスの単語頻度（100万語あたりの回数）を log にして重みづけ平均：
Thai National Corpus 0.5 ／ OSCAR（Web文章）0.3 ／ Thai Textbook Corpus 0.2。
コーパスごとに単語の区切り方がちがう（例: OSCAR は ผลงาน を ผล+งาน に切る）ので、その語が無いコーパスは計算から外す。
タイ文字だけの語で、辞書（PyThaiNLP 単語リスト or 王立学術院辞典の見出し）にある語だけ。辞書に無い人名は外す。
最後に AI が「単語の切れ端（บุ, ไซ など）・人名」と判定した語を外し、上位5000語にした。

## 出典・ライセンス
| 使ったもの | ライセンス |
| --- | --- |
| Thai National Corpus 単語頻度（PyThaiNLP `tnc_freq.txt`） | CC0-1.0 |
| OSCAR 単語頻度（PyThaiNLP corpus `oscar_icu`） | CC0-1.0 |
| Thai Textbook Corpus 単語頻度（PyThaiNLP `ttc_freq.txt`） | CC0-1.0 |
| PyThaiNLP 単語リスト・王立学術院辞典見出し・人名リスト（絞りこみにだけ使用） | CC0-1.0 ／ 人名リストは CC BY-SA 4.0（語は収録していない） |
| [PyThaiNLP](https://github.com/PyThaiNLP/pythainlp)（ライブラリ） | Apache-2.0 |
| [TLTK](https://pypi.org/project/tltk/)（読みの下書き） | BSD-3-Clause |
| 日本語訳・品詞・テーマ・メモ・例文・読みの直し | AI（Google Gemini 3.8 Flash, OpenRouter 経由）で作成 |

頻度データは CC0 なので、このリスト（`words.csv`）は自由に配布・加工できる形で作ってある。配布するときのライセンスは未定（決めたらここに書く）。
AI が作った訳・例文には間違いが含まれる可能性がある。

### 参考にしたもの
- チュラロンコン大学 Thai National Corpus 頻出5000語リスト
  - https://www.scribd.com/document/708253442/Chula-5000-Thai-Frequency-List-VOL
  - https://geebee101.github.io/newthai/reference
- 結果がこのリストとかなり近くなるのは、同じ Thai National Corpus の頻度を主に使っているため。リストそのものはコピーしていない。

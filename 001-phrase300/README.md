# 001 フレーズ300

## 台帳（データベース）: `phrase300.json`

フレーズ300のすべてが入った **1つのファイル**。ページ・動画モード・音声づくりは全部ここから読む。
読み書きは `db.py`（`db.load()` / `db.save()`）。

| 場所 | 中身 |
|---|---|
| `phrases[].id / level / category` | 番号 / レベル(1〜3) / カテゴリ |
| `phrases[].th / ja` | タイ語 / 日本語訳 |
| `phrases[].reading.ja` | カタカナの読み |
| `phrases[].words[]` | 単語ごとの `th` / `reading.ja` / `meaning.ja`（動画モードで光る単位） |
| `phrases[].audio.ja / th` | 1フレーズ音声の `file` / `tts_text`（読ませた文） / `speech`（声のある秒） / `duration` |
| `phrases[].translations / tags / note` | これから足す場所（他の言語の訳・場面やていねいさの印・メモ） |
| `levels[]` | 初級・中級・上級の範囲、レベル別音声、`timeline`（音声の中の区間の秒） |

言語で変わる項目は `{"ja": …}` のように言語コードで持つ。
別の言語向け（例: 日本語を学ぶタイ人向け）を作る時は、ここに `"th"` や `"en"` を足していく。

## 作り方の流れ

```
python3 001-phrase300/generate_audio.py        # 台帳 → 1フレーズ音声（あるものはスキップ）
python3 001-phrase300/speech_bounds.py         # 声のある秒 → 台帳
python3 001-phrase300/build_combined.py --start 1 --end 100 --name lv1   # レベル別音声＋timeline → 台帳（lv2,lv3も）
python3 001-phrase300/build_docs.py && python3 site/build_site.py        # 台帳 → docs
```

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

## タイ人向け（日本語を学ぶ人）: `docs/th/`  ภาษาญี่ปุ่น 300 วลี

同じ台帳・同じ1フレーズ音声から作る（TTSの追加なし）。画面の文字はタイ語。

| 場所 | 中身 |
|---|---|
| `phrases[].ja_words[]` | 日本語文（`audio.ja.tts_text`）の区切り。`ja` / `kana` / `romaji` / `reading.th`（タイ文字の読み）/ `meaning.th`。動画モードで光る単位（Claudeサブエージェント作） |
| `phrases[].tips.th` | タイ人向けのひとことメモ（ことわざ・タメ口など。約40文） |
| `category.th` / `levels[].name.th` | カテゴリ・レベル名のタイ語 |
| `levels[].th_edition` | タイ人向けレベル別音声（チャイム → タイ語1回 → 日本語 ふつう2回＋1.25倍3回）と timeline |

```
python3 001-phrase300/build_combined.py --start 1 --end 100 --name th_lv1 --edition th   # th_lv2,3 も（並列で走らせない: 台帳を同時に書くため）
python3 001-phrase300/build_docs_th.py && python3 site/build_site.py
```

## ショート動画の企画: `shorts/shorts.json`

300フレーズを「1本＝1つの場面×3フレーズ」に分けたショート動画（縦・30〜40秒）の企画台帳（全103本。300フレーズを全部1回ずつ＋300にない新フレーズの3本）。
`sid`（おすすめ投稿順）/ `priority`（A すぐ作る・B 次・C 中上級ネタ）/ `series` / `hook`（最初の2秒）/ `who`（誰向け）/ `why`（なぜ喜ばれる）/ `phrases`（phrase300 の id。null は新フレーズで th/ja を直接持つ）/ `status`（idea→ready→made→posted）/ `video` / `posted`。
`python3 001-phrase300/shorts/build_shorts.py` → `shorts/shorts.csv`（表計算用）と `docs/001-phrase300/shorts.html`（一覧ページ）。

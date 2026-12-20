# サンドボックス: フレーズ300 の動画（YouTube / Shorts）試作

## すぐ作り直すメモ（mp4 は GitHub に置かない。YouTube に上げてから PWA に組み込む）
直したら、このフォルダ（docs/sandbox/video）で:
- 長い動画（横16x9）: `python3 build_video.py lv1` → `CRF=28 node render.mjs h lv1 3`（約20〜30分）。lv1=初級 / mid100=中級 / lv3=上級。100MB を超えたら `ffmpeg -i X.mp4 -c:v libx264 -crf 30 -c:a copy Y.mp4` で再圧縮（YouTube に上げるだけなら不要）。
- ショート（縦9x16）: `python3 build_video.py S001` → `CRF=23 node render.mjs v S001 3`（1本約45秒）。番号は 001-phrase300/shorts/shorts.json の sid。
- 先にルートで `npm install`（フォントの @fontsource・playwright）。絵は img/（無い番号だけ `python3 gen_illust.py lv1_extra.json` 等、OpenRouter で約$0.007/枚）。
- 直す場所: 文言・フレーズ → 001-phrase300/phrase300.json（新フレーズは shorts/new_phrases.json）/ 場面・ワンポイント・絵の指示 → *_extra.json / 見た目 → scene.html / ショートのフック → shorts.json。
- タイ文字44字のショート（縦9x16, 003 の合体アニメ）: `python3 build_letters.py L01`（all で全部）→ `CRF=23 node render.mjs v L01 3`（L\d\d は scene_letters.html を使う。1本約2分・約4MB・73〜92秒）。先に `pip install tltk nltk scikit-learn sklearn-crfsuite gensim`（003 の読み・単語カードに必要）。控え: プロジェクトのファイル置き場 003-thai-letters/shorts/。
- できた mp4 の控え: プロジェクトのファイル置き場 video-sandbox/（長い動画3本）と shorts/（zip 3つ）。下の mp4 名は書き出したときの名前（GitHub には無い）。


- 30秒サンプル: `sample_16x9.mp4`（YouTube 横 1920x1080）/ `sample_9x16.mp4`（Shorts 縦 1080x1920）。
- 初級100フレーズ（No.1〜100, 約16分, 横, AIイラスト＋レイアウトC＋3回でタイ文字フォントを変える）: `lv1_16x9.mp4`。チャプターは `chapters_lv1.txt`。
- 中級100（No.101〜200, 約19分）: `mid100_16x9.mp4` / `chapters_mid100.txt`。上級100（No.201〜300, 約22分）: `lv3_16x9.mp4` / `chapters_lv3.txt`。絵の指示は `mid100_extra.json` / `lv3_extra.json`。
- 中級100（No.101〜200）・30秒サンプルの mp4 は容量のため削除（2026-12-19）。`build_video.py mid100` / `sample` で作り直せる。YouTube のチャプターは `chapters_mid100.txt`。
スマホで見る: `index.html`。

## だれ向け・なぜ見続けるか
- タイに住む（行く）日本人。「明日お店で使える」が一番うれしい → 場面でしぼる（屋台・カフェ）。
- 最初の2秒で「何が得られるか」を言い切る（フック）。
- 日本語 → 3秒カウントダウン（自分で考える）→ 答え。クイズにすると最後まで見る。
- 単語ごとに光る＋読み＋意味。ふつう → ゆっくり → もう一回 の3回で耳に残す。
- ワンポイント（現地あるある）で「へえ」を1つ。最後はまとめカード（スクショ・保存用）。

## 仕組み（HTML → mp4）
HyperFrames や Remotion と同じ考え方。ブラウザで画面を作り、1コマずつ時間を進めて撮影 → ffmpeg で mp4。
1. `build_video.py <名前>` … 台帳 `001-phrase300/phrase300.json` と既存の1フレーズ音声から、タイムライン `data_<名前>.js` と音声 `build/audio_<名前>.wav` を作る（TTSの追加なし）。動画の種類は中の `CONFIGS` に書く（`sample` / `mid100`）。
2. `scene.html?d=<名前>` … `window.seek(t)` で t 秒の画面を描く。アニメは t だけで決まるので毎回同じ絵になる。ブラウザで直接開くとプレビュー再生（音なし）。長い文は自動で文字を小さくする。6本以上ならカテゴリの区切り画面と「23 / 100」表示。
3. `render.mjs <h|v> <名前> [並列数]` … Playwright（Chromium）で 30fps 撮影 → ffmpeg（H.264 + AAC）。並列数ぶんに分けて同時に撮り、最後につなぐ。
- `gen_illust.py` … 丸枠のAIイラスト（OpenRouter の openai/gpt-image-2 low, 1枚約$0.0065）。主人公と画風は固定、場面だけ英語で書く。
- タイ人向け（別チャンネル）の絵: `python3 gen_illust.py lv1_extra.json --th` → `img_th/`（LINEスタンプ風、主人公＝バンコクの日系企業で働くタイ人女性。各 extra の `prompt_th` を使う）。
- `lv1_extra.json` … 初級100の絵文字・場面・ワンポイント・絵の指示（prompt, 英語）。`python3 gen_illust.py lv1_extra.json` で img/001〜100.jpg（既にある絵はとばす）。
- `mid100_extra.json` … 中級100の絵文字・場面・ワンポイント（Claudeサブエージェント作）。

```
cd docs/sandbox/video && npm i          # フォント（@fontsource の Kanit / M PLUS Rounded 1c）
python3 build_video.py sample            # どこから実行してもOK
node render.mjs h sample 2               # 横（約45秒）
node render.mjs v sample 2               # 縦
python3 build_video.py mid100
CRF=23 node render.mjs h mid100 3        # 約18分半の動画（GitHub の100MB制限があるので画質を少し下げる）
```

## 3つのタイ文字フォント（CONFIGS の `"fonts": True`）
1回目 Kanit（ふつう体・ループなし：看板・スマホ）→ ゆっくり Sarabun（教科書体・ループあり：教科書・書類）→ もう一回 Mali（手書き風）。いろいろな字形に慣れるため。`scene.html?fonts=1` で試せる。

## 調べたこと（2026-12）
- みんなのやり方は大きく2つ。
  - **コードで動画を描く**: Remotion（React）/ HyperFrames（HTML, HeyGen製, Apache-2.0）。中身は「ヘッドレスChrome で1コマずつ撮影 → FFmpeg」。今回の自作と同じ。
  - **AI生成の映像・アバター**: HeyGen（しゃべる人）、Higgsfield / Kling / Veo など（実写風クリップ）。有料・1本ずつ課金。
- Claude Code 用「スキル」は、上のツールの“レシピ集”（`remotion-dev/skills`, `heygen-com/hyperframes` など）。AIがきれいなアニメを書きやすくなる手引きで、なくても作れる。
- この環境には Chromium・Playwright・ffmpeg・Node 22 がすでにある → 追加のスキルなしで作れる。

## 次の候補
- イラスト: 30秒サンプルは AIイラスト（`gen_illust.py` → `img/042.jpg` など、CONFIGS の `img`）＋レイアウトC（`"layout": "c"`：問題中は絵が大きく、答えで小さくなる）。`scene.html?lay=a|b|c` で他の案も見られる。無いフレーズは絵文字。中級100は未対応。
- 単語の光るタイミングは `align_words.py`（声が出ている範囲＋音節数＋音のくぼみ）。前の「文字数割り」は speech の後ろの無音（平均0.2秒、最大0.57秒）まで割り振っていて、後ろの単語ほど遅れていた。
- 10本・30本と量産するなら、テーマ（場面）ごとに `PICK` を自動で選ぶ。

## ショート動画（縦・3フレーズ）
- 企画台帳 `001-phrase300/shorts/shorts.json` の sid を名前にする: `python3 build_video.py S001` → `CRF=23 node render.mjs v S001 3`（1本約45秒）。
- 表紙はフック（だれの悩みか）が主役＋絵3枚＋「3フレーズで言える」。区切り（、！？＋）か、まん中に近い助詞で改行して1行ずつ縮める。
- mp4 と data_S*.js は gitignore。動画はプロジェクトのファイル置き場（shorts/）へ。

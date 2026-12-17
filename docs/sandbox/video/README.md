# サンドボックス: フレーズ300 の動画（YouTube / Shorts）試作

30秒サンプル: `sample_16x9.mp4`（YouTube 横 1920x1080）/ `sample_9x16.mp4`（Shorts 縦 1080x1920）。
スマホで見る: `index.html`。

## だれ向け・なぜ見続けるか
- タイに住む（行く）日本人。「明日お店で使える」が一番うれしい → 場面でしぼる（屋台・カフェ）。
- 最初の2秒で「何が得られるか」を言い切る（フック）。
- 日本語 → 3秒カウントダウン（自分で考える）→ 答え。クイズにすると最後まで見る。
- 単語ごとに光る＋読み＋意味。ふつう → ゆっくり → もう一回 の3回で耳に残す。
- ワンポイント（現地あるある）で「へえ」を1つ。最後はまとめカード（スクショ・保存用）。

## 仕組み（HTML → mp4）
HyperFrames や Remotion と同じ考え方。ブラウザで画面を作り、1コマずつ時間を進めて撮影 → ffmpeg で mp4。
1. `build_sample.py` … 台帳 `001-phrase300/phrase300.json` と既存の1フレーズ音声から、タイムライン `sample_data.js` と音声 `build/audio.wav` を作る（TTSの追加なし）。
2. `scene.html` … `window.seek(t)` で t 秒の画面を描く。アニメは t だけで決まるので毎回同じ絵になる。ブラウザで直接開くとプレビュー再生（音なし）。
3. `render.mjs` … Playwright（Chromium）で 30fps 撮影 → ffmpeg（H.264 + AAC）。

```
cd docs/sandbox/video && npm i          # フォント（@fontsource の Kanit / M PLUS Rounded 1c）
python3 build_sample.py                  # どこから実行してもOK
node render.mjs h   # 横  （約1分）
node render.mjs v   # 縦  （約1分）
```
使うフレーズや場面・ワンポイントは `build_sample.py` の `PICK` と `TITLE` を書きかえる。

## 調べたこと（2026-12）
- みんなのやり方は大きく2つ。
  - **コードで動画を描く**: Remotion（React）/ HyperFrames（HTML, HeyGen製, Apache-2.0）。中身は「ヘッドレスChrome で1コマずつ撮影 → FFmpeg」。今回の自作と同じ。
  - **AI生成の映像・アバター**: HeyGen（しゃべる人）、Higgsfield / Kling / Veo など（実写風クリップ）。有料・1本ずつ課金。
- Claude Code 用「スキル」は、上のツールの“レシピ集”（`remotion-dev/skills`, `heygen-com/hyperframes` など）。AIがきれいなアニメを書きやすくなる手引きで、なくても作れる。
- この環境には Chromium・Playwright・ffmpeg・Node 22 がすでにある → 追加のスキルなしで作れる。

## 次の候補
- イラスト: 今は絵文字。場面イラスト（屋台・カフェ）を画像生成で作るなら、API の使い方の方針（OpenRouter は TTS だけ）を決めてから。
- 単語の光るタイミングは文字数割りの目安。もっと正確にするなら音声解析。
- 10本・30本と量産するなら、テーマ（場面）ごとに `PICK` を自動で選ぶ。

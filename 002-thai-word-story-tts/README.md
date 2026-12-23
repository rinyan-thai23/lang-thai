# 002 タイ語単語ストーリー（thai-word-story-tts）

リスニング全振りの教材。本体はタイ語のドラマ音声、日本語訳はテキストで読むだけ、単語集は見るだけ。
100語前後ごとに1シーズン（毎回テーマを変えてよい）。単語はシーズン全体で2回以上出す。

- `beginner_100.csv` … 初級100（試作）。列: no, level, category, ngsl_rank, ngsl_word, thai, reading, japanese, example_th, example_reading, example_ja, note
- `intermediate_candidates.csv` … 初級から外した14語（中級に回す候補）
- `drama_beginner.tsv` … 初級ドラマ「忘れ物の携帯」全5話の台本（タイ語・日本語訳、話者つき。音声化の元）
- `intermediate1_100.csv` … 中級①100語（8カテゴリ、列は初級と同じ）。初級語とは重複なし
- `drama_intermediate1.tsv` … 中級ドラマ①「盗まれた歌」全5話（初級ドラマの続き、200行。中級①100語すべて2回以上）
- `generate_audio.py` … 台本を話者ごとの声で音声化（1行ずつ保存・再開可）→ 話ごとに結合。OpenRouterのシークレットがある環境（Default）で実行。`--drama m1` で中級①（m1_ch1.mp3 …）
- `build_docs.py` … docs/002-thai-word-story-tts/ のドラマページを生成（1巻＝1ページ: 各話トグル＋その巻の単語集トグル。DRAMAS に足せば増やせる）

## 全体の計画
- 初級100語（済み）→ 中級 100語×7本（〜800語）→ 上級 150〜200語×10本くらい（〜2792語）
- 1本ごと: 単語を選ぶ → 台本と日本語訳 → 本人チェック → OKなら音声化
- 中級からは文を長く、つなぎことば（เพราะ・ถ้า・เลย…）や気持ちのことばを増やす。前の本の単語も混ぜて自然に復習

## 作り方のルール
- 選び方: archive/002-NGSL_EN_JA_TH の NGSL ベース（NGSL_1.2_TH_base_2792.csv）から「バンコクで今日使うか」（あいさつ・自己紹介・買い物・食事・移動）で選ぶ。NGSL順位は参考。
- 訳語: 辞書の硬い訳より会話の形（例 สัปดาห์→อาทิตย์、ต้องการ→อยาก、อย่างไร→ยังไง）。
- 多義語: よく使う意味を1つ採用。残りは note に書き、上の段階で別カード。
- NGSLにない必須語（อร่อย、เผ็ด、ห้องน้ำ）は例文の中で覚える。
- 英語の列（ngsl_word）は管理用。ページには出さない。
- 音声はまだ作らない（手触りを見てから）。

## ポッドキャスト（podcast/）
- 日本人向け番組「聞くだけタイ語ドラマ」。各話の前に日本語のあらすじと「今日の3語」、後ろに次回予告をつける。
- `podcast/intros.tsv` に1話1行で前ふりを書く → `podcast/build_podcast.py` で音声と `output/episodes.json` → `site/podcast/publish.py` で R2 と Worker（lang-thai-podcast）へ。
- 番組名・説明文・公開開始日は `site/podcast/show.json`。最初の5話は同時、あとは毎日1話ずつ自動で出る（Worker が公開日で絞る）。

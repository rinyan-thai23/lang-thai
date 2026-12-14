# 003 単語フレーズ（タイ語・日本語）

リスニング全振りの教材。本体はタイ語のドラマ音声、日本語訳はテキストで読むだけ、単語集は見るだけ。
100語前後ごとに1シーズン（毎回テーマを変えてよい）。単語はシーズン全体で2回以上出す。

- `beginner_100.csv` … 初級100（試作）。列: no, level, category, ngsl_rank, ngsl_word, thai, reading, japanese, example_th, example_reading, example_ja, note
- `intermediate_candidates.csv` … 初級から外した14語（中級に回す候補）
- `drama_beginner.tsv` … 初級ドラマ「忘れ物の携帯」全5話の台本（タイ語・日本語訳、話者つき。音声化の元）
- `generate_audio.py` … 台本を話者ごとの声で音声化（1行ずつ保存・再開可）→ 話ごとに結合。OpenRouterのシークレットがある環境（Default）で実行
- `build_docs.py` … docs/003-word-phrase/ の beginner.html と drama.html を生成

## 作り方のルール
- 選び方: 002 の NGSL ベースから「バンコクで今日使うか」（あいさつ・自己紹介・買い物・食事・移動）で選ぶ。NGSL順位は参考。
- 訳語: 辞書の硬い訳より会話の形（例 สัปดาห์→อาทิตย์、ต้องการ→อยาก、อย่างไร→ยังไง）。
- 多義語: よく使う意味を1つ採用。残りは note に書き、上の段階で別カード。
- NGSLにない必須語（อร่อย、เผ็ด、ห้องน้ำ）は例文の中で覚える。
- 英語の列（ngsl_word）は管理用。ページには出さない。
- 音声はまだ作らない（手触りを見てから）。

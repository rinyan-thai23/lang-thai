# 002 NGSL 英日タイ単語帳

- データ: `NGSL_1.2_EN_JA_TH_2809.csv`（2,809語、UTF-8 BOM付き）
- 列: rank / word / japanese / thai / sfi / frequency_per_million / variants / translation_status / review_flags / note
- 日本語とタイ語は全角「；」区切りで意味の順番が対応。
- 訳はAI作成の初稿（全行 ai_draft）。ネイティブ校閲は未実施。

## タイ語学習用ベース
- `NGSL_1.2_TH_base_2792.csv`: 上の2,809語から、タイ語学習に不要な17語を外したもの（列・訳は元のまま）
- `NGSL_1.2_TH_excluded_17.csv`: 外した17語と理由（冠詞、英語特有の助動詞、再帰代名詞、重複、説明訳しかない語など）

## 出典
New General Service List 1.2 by Charles Browne, Brent Culligan and Joseph Phillips.
https://www.newgeneralservicelist.com/new-general-service-list
License: CC BY-SA 4.0 https://creativecommons.org/licenses/by-sa/4.0/
日本語・タイ語訳を追加した改変版（NGSL公式訳ではない）。

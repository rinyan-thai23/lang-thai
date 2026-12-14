# NGSL 英語・日本語・タイ語 単語データベース

作成日：2026-12-14（Asia/Bangkok）  
版：0.1 / 翻訳初稿

NGSL 1.2の英語見出し2,809語すべてに、日本語とタイ語の基本訳を追加しました。英語を基準に、三言語の語彙教材を作るためのデータです。

## ファイル

| ファイル | 内容 |
|---|---|
| NGSL_1.2_EN_JA_TH_2809.tsv | 主データ。1見出し語につき1行、全2,809行 |
| NGSL_1.2_EN_JA_TH_2809.csv | 同じ内容。ExcelやGoogleスプレッドシートへの取り込み用 |
| NGSL_1.2_EN_JA_TH_2809.json | 同じ内容。Web教材・プログラム連携用 |
| NGSL_1.2_EN_JA_TH_meanings.tsv | 複数の意味を行に分けた3,712行。訳の対応を個別編集する場合に使用 |
| translations.txt | 英語・日本語・タイ語の編集元。パイプ区切り、1見出し1行 |
| build.py | 編集元から出力ファイルを再作成し、整合性を確認するPythonスクリプト |
| validation.json | 件数・欠落・重複・原本維持などの確認結果 |
| sources.md | 出典・利用条件・確認範囲 |
| original/ | 翻訳追加前の英語データと公式原本。変更せずに保管 |

TSV/CSVはUTF-8 BOM付きです。文字化けする場合は、アプリの「インポート」でUTF-8を指定してください。英語見出しを文字列として取り込み、TRUE / FALSEを論理値に変換しない設定にしてください。

## 列の意味

| 列 | 内容 |
|---|---|
| rank | 元の頻度順位。1〜2809。難易度や教材の推奨順ではない |
| word | 元の英語見出し。I、TRUE、FALSEを含め原表記を維持 |
| japanese | 日本語の基本訳・短い説明訳 |
| thai | 日本語と対応するタイ語の基本訳・短い説明訳 |
| sfi | 元データのSFI（Standardized Frequency Index） |
| frequency_per_million | 元データの調整済み100万語当たり頻度 |
| variants | teaching版にある語形。半角の縦棒で区切る。訳は各語形ではなく見出し語に付与 |
| translation_status | 全行 ai_draft。AI作成初稿、母語話者校閲未実施 |
| review_flags | function_word＝機能語、multiple_meanings＝意味が複数、usage_note＝個別注記あり。空欄も校閲済みを意味しない |
| note | 同形語の区別、文法機能、タイ語の呼称など、必要な確認メモ |

## 訳の読み方

- 全角「；」で区切った意味は、日本語とタイ語で同じ順番に対応させています。
- 日本語の「・」やタイ語の「／」は、近い言い換え・関連表現を同じ意味グループ内にまとめるために使っています。
- 例：bank → 銀行；川岸 → ธนาคาร；ตลิ่ง。
- すべての語義・品詞・熟語を収録する辞書ではありません。比較的基本的な意味を選んだ初稿です。語義の並び順は、語義別の頻度を実測した順位ではありません。
- 冠詞・前置詞・助動詞などは、短い説明訳を含みます。英語の一語をタイ語の一語に機械的に置換するための表ではありません。
- タイ語の人称、家族呼称、動詞の使い分けなどは場面によって変わります。
- foundは「設立する」、roseは「バラ」、leftは「左」の見出しとして扱います。find / rise / leaveの過去形とは区別しています。
- meanings版のmeaning_noは、この初稿内の編集用番号です。公的な辞書の語義番号ではなく、編集で変わることがあります。entry_idは元の順位から作成しています。

## 今回の範囲と品質確認

**2,809語の翻訳追加は完了。公開教材としての言語校閲は未完了です。**

確認した内容：

- 元データと行数・見出し・順序が一致すること。
- 日本語・タイ語の空欄、見出しの重複がないこと。
- 日本語／タイ語の意味グループ数が一致すること。
- 頻度順位、SFI、頻度値、語形データを変更していないこと。
- TSV/CSVを書き出して読み戻してもデータが一致すること。
- 多義語・機能語・同形語などの限定的な読み直し。

全2,809語を外部辞書と一件ずつ照合したものではありません。タイ語母語話者による自然さ・語義対応の校閲も未実施です。英語語義の外部確認はsources.md記載の限定的な確認のみで、日本語・タイ語が辞書検証済みという意味ではありません。全行を同じai_draftで管理しています。

発音、声調、例文、品詞の網羅的な分類、学習レベル、反復教材への組み込みは今回まだ追加していません。NGSLの補足52語も今回の2,809語には含めていません。

## 今後の編集

1. translations.txtの該当行を編集する。
2. 日本語とタイ語の「；」の数・順序を合わせる。
3. `python build.py` を実行する（Python標準ライブラリのみ）。
4. 注記を変更する場合はbuild.pyのnotesも編集する。

学習画面には英語・日本語・タイ語の3列を基本として表示し、頻度値・管理フラグ・校閲メモは管理画面に置く想定です。例文や反復学習は、訳の意味グループを選んだ上で追加すると、異なる意味の混在を防ぎやすくなります。

## 出典・ライセンス

原資料：New General Service List 1.2。原著者：Charles Browne、Brent Culligan、Joseph Phillips。

- 公式：https://www.newgeneralservicelist.com/new-general-service-list
- ライセンス：CC BY-SA 4.0 https://creativecommons.org/licenses/by-sa/4.0/

原資料はパブリックドメインではなくCC BY-SA 4.0です。本パッケージの改変データにも同ライセンスを適用します。出典・著作者・ライセンスリンクを表示し、日本語・タイ語の訳を追加した改変版であることを明示してください。改変資料を配布する場合は、同ライセンスの継承条件等に従ってください。

訳は本プロジェクト用にChatGPTが作成したもので、NGSL公式翻訳ではありません。原著者による承認・監修を意味しません。

公開時の表記例：

> Based on New General Service List 1.2 by Charles Browne, Brent Culligan and Joseph Phillips. Source: https://www.newgeneralservicelist.com/new-general-service-list . Licensed under CC BY-SA 4.0: https://creativecommons.org/licenses/by-sa/4.0/ . Adaptation: Japanese and Thai draft glosses and editorial notes added with ChatGPT on 2026-12-14; original ranking, frequency values and teaching variants preserved. This adaptation is shared under CC BY-SA 4.0. Not an official NGSL translation; no endorsement implied.

# lang-thai の作業ルール

## 公開サイトの更新（2026-12-20, Ryo指示）
- docs/ の中身を変えたら、作業の終わりに必ず Ryo に「公開サイトも更新しますか？」と聞く。勝手に上げない・聞き忘れない。
- OK が出たら: `python3 site/build_cloudflare.py && python3 site/sync_r2.py`（変わったファイルだけ上がる）
- 公開先: 日本人向け https://lang-thai.rinyan.workers.dev ／ タイ人向け https://lang-thai-th.rinyan.workers.dev
- 仕組み: R2バケット lang-thai-site（ja/・th/）＋ Worker lang-thai / lang-thai-th（site/worker/worker.js）。自動デプロイはない。

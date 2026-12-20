"""Cloudflare（R2＋Worker）用に docs/ から公開フォルダを2つ作る。
  dist/ja : 日本人向け（docs 全体。sandbox は除く）  → https://lang-thai.rinyan.workers.dev
  dist/th : タイ人向け（docs/th を一番上に）          → https://lang-thai-th.rinyan.workers.dev
タイ人向けを別サイトにするのは、スマホに別アプリ（別アイコン）として入れられるようにするため。
使い方: python3 site/build_cloudflare.py && python3 site/sync_r2.py
"""
import re, shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS, DIST = ROOT / "docs", ROOT / "dist"
JA_URL = "https://lang-thai.rinyan.workers.dev/"
TH_URL = "https://lang-thai-th.rinyan.workers.dev/"

shutil.rmtree(DIST, ignore_errors=True)

# 日本人向け: docs そのまま（sandbox=動画づくりの作業場 は出さない）
ja = DIST / "ja"
shutil.copytree(DOCS, ja, ignore=shutil.ignore_patterns("sandbox"))
idx = ja / "index.html"
idx.write_text(idx.read_text().replace('href="th/index.html"', f'href="{TH_URL}"'))

# タイ人向け: th/ を一番上に、共通ファイルを横に置く
th = DIST / "th"
shutil.copytree(DOCS / "th", th)
for name in ("app.css", "app.js"):
    shutil.copy(DOCS / name, th / name)
shutil.copytree(DOCS / "icons", th / "icons")
for p in th.iterdir():
    if p.suffix in (".html", ".js", ".webmanifest") and p.name != "app.js":
        t = p.read_text()
        t = t.replace('href="../index.html"', f'href="{JA_URL}"').replace('"../', '"')
        p.write_text(t)

# タイ人向けの sw.js: 本体の sw.js を使い、保存するページの一覧だけ差し替える
sw = (DOCS / "sw.js").read_text()
shell = ['"./"'] + [f'"./{p.relative_to(th).as_posix()}"' for p in sorted(th.rglob("*"))
                    if p.is_file() and p.suffix in (".html", ".js", ".css", ".webmanifest", ".png")]
sw = re.sub(r"const SHELL = \[.*?\n\];", "const SHELL = [\n  " + ",\n  ".join(shell) + "\n];", sw, flags=re.S)
sw = sw.replace("thai-pages-", "thai-th-pages-")
(th / "sw.js").write_text(sw)

for d in (ja, th):
    n = sum(1 for p in d.rglob("*") if p.is_file())
    big = max(p.stat().st_size for p in d.rglob("*") if p.is_file())
    assert n < 20000 and big < 25 * 1024 * 1024, (d, n, big)
    print(d.name, n, "files, largest", round(big / 1e6, 1), "MB")

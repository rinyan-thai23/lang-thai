"""各教材の build_docs.py から使う共通パーツ（ページの頭・音声タグ）。

新しい教材(003〜)のページを作るときは:
    import sys; sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "site"))
    from common import head, foot, audio_tag
    page = head("タイトル") + 本文 + foot()
音声は audio_tag(mp3のパス, "ファイル名.mp3", "第1話 ○○") で置く。
→ app.js が自動で「再生ボタン＋下のプレーヤー」に変えてくれる
  （続きから再生・次の話へ自動・速度・ロック画面操作・保存ボタン・聞いた✓）。
最後に python3 site/build_site.py で目次と sw.js を作り直す。
"""
import html
import shutil
import subprocess
from pathlib import Path


def duration(mp3: Path) -> float:
    """mp3の長さ（秒）。ffprobe が無ければ 0。"""
    if not shutil.which("ffprobe") or not mp3.exists():
        return 0.0
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(mp3)],
        capture_output=True, text=True).stdout.strip()
    try:
        return float(out)
    except ValueError:
        return 0.0


def audio_tag(mp3: Path, src: str, title: str) -> str:
    """プレーヤーに乗る音声タグ。mp3 が無ければ空文字。"""
    if not mp3.exists():
        return ""
    e = html.escape
    return (f'<audio controls preload="none" src="{e(src)}" data-title="{e(title)}" '
            f'data-dur="{duration(mp3):.0f}"></audio>')


def head(title: str, root: str = "../", style: str = "", lang: str = "ja", manifest: str = "",
         app_title: str = "タイ語") -> str:
    """<head> から <body> 開始まで。root は docs/ までの相対パス。
    lang="th" にすると app.js のボタン等もタイ語になる（/th タイ人向け）。manifest で別アプリとして追加できる。"""
    e = html.escape
    return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{e(title)}</title>
<link rel="manifest" href="{manifest or root + 'manifest.webmanifest'}">
<link rel="apple-touch-icon" href="{root}icons/apple-touch-icon.png">
<meta name="theme-color" content="#f6f4ef" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#14171c" media="(prefers-color-scheme: dark)">
<meta name="apple-mobile-web-app-status-bar-style" content="default">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="{e(app_title)}">
<link rel="stylesheet" href="{root}app.css">
{f"<style>{style}</style>" if style else ""}
<script src="{root}app.js" defer></script>
</head>
<body>
"""


def foot() -> str:
    return "</body>\n</html>\n"

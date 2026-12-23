"""dist/ja と dist/th を R2 バケット lang-thai-site（ja/・th/ の下）へ同期する。
変わったファイルだけ上げ、消えたファイルは消す。認証はプロキシが付けるので鍵はいらない。
使い方: python3 site/build_cloudflare.py && python3 site/sync_r2.py
"""
import hashlib, json, time, mimetypes, os, sys, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ACCOUNT = "04b402248ae5c56d6d24177a0f812040"
BUCKET = "lang-thai-site"
API = f"https://api.cloudflare.com/client/v4/accounts/{ACCOUNT}/r2/buckets/{BUCKET}/objects"
DIST = Path(__file__).resolve().parent.parent / "dist"
TYPES = {".webmanifest": "application/manifest+json", ".js": "text/javascript; charset=utf-8",
         ".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8",
         ".json": "application/json", ".csv": "text/csv; charset=utf-8", ".md": "text/plain; charset=utf-8",
         ".txt": "text/plain; charset=utf-8", ".mp3": "audio/mpeg", ".mp4": "video/mp4", ".svg": "image/svg+xml"}

def call(method, url, data=None, ctype=None):
    req = urllib.request.Request(url, data=data, method=method, headers={"Authorization": "Bearer dummy"})
    if ctype: req.add_header("Content-Type", ctype)
    for i in range(8):
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                return json.load(r)
        except Exception as e:
            if i == 7: raise
            time.sleep(min(60, 5 * 2 ** i))  # API は5分に1200回まで。429 が出たら待つ

def remote():
    out, cursor = {}, None
    while True:
        q = "?per_page=1000" + (f"&cursor={urllib.parse.quote(cursor)}" if cursor else "")
        d = call("GET", API + q)
        for o in d["result"]: out[o["key"]] = o["etag"]
        cursor = (d.get("result_info") or {}).get("cursor")
        if not (d.get("result_info") or {}).get("is_truncated"): return out

def main():
    have = remote()
    local = {}
    for site in ("ja", "th"):
        for p in (DIST / site).rglob("*"):
            if p.is_file(): local[f"{site}/{p.relative_to(DIST / site).as_posix()}"] = p
    todo = [k for k, p in local.items() if have.get(k) != hashlib.md5(p.read_bytes()).hexdigest()]
    # 同じバケットに fb/（Facebook自動投稿）と podcast/ もあるので、消すのは ja/・th/ の中だけ
    gone = [k for k in have if k.startswith(("ja/", "th/")) and k not in local]
    print(f"{len(local)} files, upload {len(todo)}, delete {len(gone)}")

    def up(k):
        p = local[k]
        ctype = TYPES.get(p.suffix) or mimetypes.guess_type(p.name)[0] or "application/octet-stream"
        call("PUT", f"{API}/{urllib.parse.quote(k)}", p.read_bytes(), ctype)
    def rm(k): call("DELETE", f"{API}/{urllib.parse.quote(k)}")
    with ThreadPoolExecutor(4) as ex:
        for i, _ in enumerate(ex.map(up, todo), 1):
            if i % 500 == 0: print(i, "/", len(todo), flush=True)
        list(ex.map(rm, gone))
    print("done")

main()

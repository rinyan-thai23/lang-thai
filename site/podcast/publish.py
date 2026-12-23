"""ポッドキャストを公開・更新する（R2 の podcast/drama/ と Worker lang-thai-podcast）。
使い方: python3 002-thai-word-story-tts/podcast/build_podcast.py && python3 site/podcast/publish.py
持ち主確認のときだけ --email アドレス をつける（つけずに動かすと番組データから消える。アドレスは repo に残さない）。
--data をつけると、音声は上げ直さず番組データだけ更新する。
show.json の start（最初の公開日時、例 2026-12-25T06:00:00+07:00）を入れてから動かす。start は公開後に変えない。
"""
import argparse
import json
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ACCOUNT, NAME = "04b402248ae5c56d6d24177a0f812040", "lang-thai-podcast"
API = f"https://api.cloudflare.com/client/v4/accounts/{ACCOUNT}"
HERE = Path(__file__).resolve().parent
POD = HERE.parent.parent / "002-thai-word-story-tts" / "podcast"


def call(method: str, path: str, data: bytes = b"", ctype: str = "application/json") -> dict:
    req = urllib.request.Request(API + path, data=data or None, method=method,
                                 headers={"Authorization": "Bearer dummy", "Content-Type": ctype})
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.load(r)


def main() -> None:
    show = json.loads((HERE / "show.json").read_text(encoding="utf-8"))
    ap = argparse.ArgumentParser()
    ap.add_argument("--email", default="")
    ap.add_argument("--data", action="store_true")
    args = ap.parse_args()
    show["email"] = args.email
    if not show["start"]:
        sys.exit("show.json の start が空です（公開日が未定）")
    episodes = json.loads((POD / "output" / "episodes.json").read_text(encoding="utf-8"))
    put = lambda name, data, ctype: call("PUT", f"/r2/buckets/lang-thai-site/objects/podcast/drama/{name}", data, ctype)
    if not args.data:
        put("cover.jpg", (POD / "cover.jpg").read_bytes(), "image/jpeg")
        with ThreadPoolExecutor(4) as ex:
            list(ex.map(lambda e: put(e["file"], (POD / "output" / e["file"]).read_bytes(), "audio/mpeg"), episodes))
    put("episodes.json", json.dumps({"show": show, "episodes": episodes}, ensure_ascii=False).encode(), "application/json")
    # Worker 本体
    meta = {"main_module": "worker.js", "compatibility_date": "2026-01-01",
            "bindings": [{"type": "r2_bucket", "name": "BUCKET", "bucket_name": "lang-thai-site"}]}
    b = "----podcast"
    body = (f'--{b}\r\nContent-Disposition: form-data; name="metadata"\r\nContent-Type: application/json\r\n\r\n{json.dumps(meta)}\r\n'
            f'--{b}\r\nContent-Disposition: form-data; name="worker.js"; filename="worker.js"\r\n'
            f'Content-Type: application/javascript+module\r\n\r\n{(HERE / "worker.js").read_text(encoding="utf-8")}\r\n--{b}--\r\n')
    call("PUT", f"/workers/scripts/{NAME}", body.encode(), f"multipart/form-data; boundary={b}")
    call("POST", f"/workers/scripts/{NAME}/subdomain", json.dumps({"enabled": True}).encode())
    print(f"公開: https://{NAME}.rinyan.workers.dev/drama.xml（{len(episodes)}話ぶん）")


if __name__ == "__main__":
    main()

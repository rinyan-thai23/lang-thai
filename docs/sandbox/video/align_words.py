"""単語が光るタイミングを、音声に合わせて作る（build_video.py が使う）。

前は「文字数の割合」で割り振っていたので、声調記号や母音記号が多い語（แล้วแต่ など）で
光るのが遅れたり早まったりしていた。ここでは
  1) 単語ごとの音節数（pythainlp）で割り振る。短い音節（สะ, ประ など）は軽め。
  2) 単語の切れ目を、近くの「声が小さくなる所」（音のくぼみ）に吸い寄せる。
  3) speech の範囲には前後の無音（多いと0.4秒）が入っていることがあるので、
     本当に声が出ている所だけに割り振る（これが一番大きなズレの原因だった）。
結果は話している範囲（speech）の中の割合 0〜1 で返す。速度を変えても割合は同じ。
pip install pythainlp python-crfsuite numpy
"""
import re, subprocess
import numpy as np
from pythainlp.tokenize import syllable_tokenize

SR = 16000
HOP = 0.01  # 10ms


def syl_weight(word):
    w = 0.0
    for s in syllable_tokenize(word) or [word]:
        if s == "ๆ":
            w += 1.0
        elif re.fullmatch(r"[ก-ฮ]{1,2}ะ|[ก-ฮ]{1,2}[ัิึุ]?", s):  # สะ, ประ など短い音節
            w += 0.55
        else:
            w += 1.0
    return max(w, 0.5)


def envelope(path, trim):
    a, b = trim
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(path), "-ss", str(a), "-to", str(b),
                          "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"], capture_output=True).stdout
    x = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
    n = int(SR * HOP)
    frames = len(x) // n
    if frames < 3:
        return None
    e = np.sqrt((x[: frames * n].reshape(frames, n) ** 2).mean(1))
    return np.convolve(e, np.ones(3) / 3, mode="same")  # 少しなめらかに


def mora_weight(kana):
    """日本語（かな）の重み＝拍の数。小さいゃゅょ等は数えない。記号は無視"""
    k = re.sub(r"[、。！？!?～〜\s（）()・]", "", kana)
    return max(len(re.sub(r"[ゃゅょぁぃぅぇぉゎャュョァィゥェォヮ]", "", k)), 0.5)


def word_fracs(path, trim, words, weight=None):
    """[(start_frac, end_frac), ...] を返す。weight=mora_weight で日本語にも使える"""
    ws = [(weight or syl_weight)(w) for w in words]
    ws[-1] += 0.5  # 文の最後の音節は長く伸びる
    tot = sum(ws)
    env = envelope(path, trim)
    if env is None:
        b = [sum(ws[:i]) / tot for i in range(len(ws) + 1)]
        return [(b[i], b[i + 1]) for i in range(len(words))]
    n = len(env)
    on = env > 0.1 * env.max()
    vi = np.where(on)[0]
    v0, v1 = int(vi[0]), int(vi[-1]) + 1  # 声が出ている範囲（フレーム）
    K = len(words) - 1
    if K == 0:
        return [(v0 / n, v1 / n)]
    # 予想の切れ目: 「声が出ているフレーム」を数えて音節の重みで割り振る（途中の無音は数えない）
    cum = np.cumsum(on[v0:v1])
    exp = []
    for i in range(1, K + 1):
        target = cum[-1] * sum(ws[:i]) / tot
        exp.append(v0 + int(np.searchsorted(cum, target)))
    # 近くの音のくぼみ（音が小さい所）に少しだけ吸い寄せる。予想位置から離れるほど不利に
    b = [v0] + exp + [v1]
    win = max(2, int(0.2 * (v1 - v0) / len(words)))
    for i in range(1, K + 1):
        c = b[i]
        lo, hi = max(b[i - 1] + 5, c - win), min(v1 - 5, c + win)
        if hi > lo:
            idx = np.arange(lo, hi + 1)
            cst = env[lo:hi + 1] / env.max() + 0.3 * np.abs(idx - c) / win + (~on[lo:hi + 1]) * 0.5
            b[i] = int(idx[int(cst.argmin())])
    return [(b[i] / n, b[i + 1] / n) for i in range(len(words))]


if __name__ == "__main__":
    import json, sys
    from pathlib import Path
    P300 = Path(__file__).resolve().parents[3] / "001-phrase300"
    db = json.loads((P300 / "phrase300.json").read_text(encoding="utf-8"))
    for p in db["phrases"]:
        if str(p["id"]) in sys.argv[1:]:
            th = p["audio"]["th"]
            fr = word_fracs(P300 / th["file"], th["speech"], [w["th"] for w in p["words"]])
            d = th["speech"][1] - th["speech"][0]
            print(p["id"], [(w["th"], round(a * d, 2), round(b * d, 2)) for w, (a, b) in zip(p["words"], fr)])

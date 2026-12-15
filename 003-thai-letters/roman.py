"""タイ語 → 読み（IPA寄りの簡易表記）。tltk の発音推定を使い、表記を教材用に直す。
声調: 平声=記号なし, 低声=à, 下声=â, 高声=á, 上声=ǎ。長母音は2文字（aa）。
"""
import re
import unicodedata
import warnings

warnings.filterwarnings("ignore")
import tltk  # noqa: E402

TONE = {"1": "", "2": "̀", "3": "̂", "4": "́", "5": "̌"}
SUB = [("tɕʰ", "ch"), ("tɕ", "c"), ("cʰ", "ch"), ("kʰ", "kh"), ("pʰ", "ph"), ("tʰ", "th"), ("ŋ", "ng"),
       ("j", "y"), ("ᴐ", "ɔ"), ("ɤ", "ə"), ("ʔ", "")]
VOW = "aeiouɛɔɯə"


def syl(s: str) -> str:
    tone = s[-1]
    s = s[:-1]
    s = re.sub(r"(.)ː", r"\1\1", s)
    for a, b in SUB:
        s = s.replace(a, b)
    s = s.replace("iia", "ia").replace("ɯɯa", "ɯa").replace("uua", "ua")
    s = re.sub(r"(?<![eiouɛɔɯə])(a+)y$", r"\1i", s)
    s = re.sub(r"(?<![a-zɛɔɯə]u)(?<=[^u])uy$", "ui", s)
    # 二重母音 ia ɯa ua は長さ記号なしのままでOK。声調記号は最初の母音に付ける
    m = re.search(f"[{VOW}]", s)
    if m and TONE.get(tone):
        i = m.end()
        s = s[:i] + TONE[tone] + s[i:]
    return unicodedata.normalize("NFC", s)


# tltk がまちがえる・あいまいな語（実際の発音に合わせる）
FIX = {
    "เก่ง": "kèng",
    "แซ่บ": "sɛ̂ɛp",
    "ก็": "kɔ̂",
}


def word(th: str) -> str:
    if th in FIX:
        return FIX[th]
    ipa = tltk.nlp.th2ipa(th).replace("<s/>", "").strip()
    out = []
    for chunk in ipa.split():
        out.append("-".join(syl(x) for x in chunk.split(".") if x))
    return " ".join(out)


def phrase(th_spaced: str) -> str:
    """単語の区切りにスペースを入れたタイ語 → 単語ごとの読み。"""
    return " ".join(word(w) for w in th_spaced.split())


if __name__ == "__main__":
    import sys
    for w in sys.argv[1:]:
        print(w, word(w))

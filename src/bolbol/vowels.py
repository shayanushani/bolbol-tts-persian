#!/usr/bin/env python3
"""Write the vowels Farsi spelling leaves out. Input: a sentence and its phonemes (HomoRich or persian-g2p notation:
a e o short, A i u long, S sh, C ch, Z zh, ? glottal stop, ezafe as e/ye or -e/-ye). Output: the same sentence with
fatha, kasra, damma, shadda and the ezafe (kasra, or a small hamza over a silent heh).

One alignment over the whole sentence (dynamic programming): each letter may match the sounds it can stand for; short vowels with
no letter become a mark on the letter before them; anything else costs. bad = mismatches per letter: above MAX_BAD the sentence is
left unmarked (None), since the sound and the text disagree.
"""
import re, unicodedata

FATHA, DAMMA, KASRA, SHADDA, HAMZA, ZWNJ = "\u064e", "\u064f", "\u0650", "\u0651", "\u0654", "\u200c"
SHORT = {"a": FATHA, "o": DAMMA, "e": KASRA}
CONS = {"ب": "b", "پ": "p", "ت": "t", "ط": "t", "ث": "s", "س": "s", "ص": "s", "ج": "j", "چ": "C", "ح": "h", "ه": "h", "خ": "x", "د": "d",
        "ذ": "z", "ز": "z", "ض": "z", "ظ": "z", "ر": "r", "ژ": "Z", "ش": "S", "ع": "?", "ء": "?", "ئ": "?y", "ؤ": "?", "أ": "?", "غ": "q", "ق": "q",
        "ف": "f", "ک": "k", "گ": "g", "ل": "l", "م": "m", "ن": "n", "و": "v", "ی": "y", "ة": "t"}
SOFT = {("ن", "m"), ("ب", "p"), ("د", "t"), ("ت", "d"), ("ج", "Z"), ("ک", "g"), ("ز", "s"), ("ش", "C"), ("ق", "x"), ("س", "z"), ("گ", "k")}   # heard in fast speech
MARKS = "\u064b\u064c\u064d\u064e\u064f\u0650\u0651\u0652\u0654\u0670"
MAX_BAD = 0.08
INF = 1e9


def clean_phonemes(p):
    p = re.sub(r"[^a-zA-Z?\s]", "", p.replace("-", "")); return re.sub(r"\s+", " ", p).strip()


def vowelize(text, phonemes, ezafe_only=False):
    """(marked text or None, bad)"""
    t = re.sub(r"[\u064c-\u0652\u0670]", "", text).replace("هٔ", "ه").replace("ۀ", "ه").replace("ؤ", "ؤ").replace("ئ", "ئ").replace("أ", "أ")
    t = t.replace("ي", "ی").replace("ى", "ی").replace("ك", "ک")
    ph = clean_phonemes(phonemes)
    if t.count("ش") > ph.count("S"): ph = ph.replace("sh", "S")      # some HomoRich rows spell it "sh"
    n, m = len(t), len(ph)
    if not n or not m: return None, 1.0
    isl = [c.isalpha() for c in t]
    start = [isl[i] and (i == 0 or not isl[i - 1]) for i in range(n)]
    end = [isl[i] and (i + 1 == n or not isl[i + 1]) for i in range(n)]
    cost = [[INF] * (m + 1) for _ in range(n + 1)]; back = [[None] * (m + 1) for _ in range(n + 1)]; cost[0][0] = 0.0
    BAND = 25 + abs(n - m) // 2
    for i in range(n + 1):
        ci, bi = cost[i], back[i]; mid = i * m // n
        c = t[i] if i < n else ""
        for j in range(max(0, mid - BAND), min(m, mid + BAND) + 1):
            v = ci[j]
            if v >= INF: continue
            s = ph[j] if j < m else ""
            # sounds with no letter of their own
            if s:
                if s in SHORT: w, a = (0.1, "mark") if i and (isl[i - 1] or t[i - 1] == ZWNJ) else (1.5, "drop")
                elif s == " ": w, a = 0.3, "skip"
                elif s == "?": w, a = 0.3, "skip"
                elif s == "y": w, a = (0.4, "glide") if j and ph[j - 1] in "eaAiou" else (1.5, "drop")
                elif j and s == ph[j - 1] and i and isl[i - 1] and s not in "Aiu": w, a = 0.3, "double"
                else: w, a = 2.0, "drop"
                if v + w < ci[j + 1]: ci[j + 1] = v + w; bi[j + 1] = (i, j, a)
            if i == n: continue
            nxt = cost[i + 1]; nb = back[i + 1]
            def go(j2, w, a):
                if v + w < nxt[j2]: nxt[j2] = v + w; nb[j2] = (i, j, a)
            if not isl[i]:
                go(j, 0.0 if c != " " else 0.3, "keep")
                if c == " " and s == " ": go(j + 1, 0.0, "keep")
                continue
            two = ph[j:j + 2]
            if s and s in CONS.get(c, ""): go(j + 1, 0.0, "cons")
            elif (c, s) in SOFT: go(j + 1, 0.7, "cons")
            if c == "آ": 
                if s == "A": go(j + 1, 0, "long")
                if two == "?A": go(j + 2, 0, "long")
            elif c == "ا":
                if s == "A": go(j + 1, 0, "long")
                if two == "?A": go(j + 2, 0.4, "long")
                if start[i]: go(j, 0.0, "silent")
                elif two == "an" and end[i]: go(j + 2, 0.2, "tanvin")
                else: go(j, 0.8, "silent")
                if s in ("a", "o") and s: go(j + 1, 0.8, "loose")
            elif c == "و":
                if s == "u": go(j + 1, 0, "long")
                if s == "o": go(j + 1, 0.05, "vavo")
                go(j, 0.6, "silent")
            elif c == "ی":
                if s == "i": go(j + 1, 0, "long")
                if s == "A" and end[i]: go(j + 1, 0.3, "long")
                if two == "iy": go(j + 2, 0.1, "long")
                if s == "e": go(j + 1, 0.6, "yehe")
                go(j, 0.9, "silent")
            elif c == "ه" and end[i]: go(j, 0.1 if j and ph[j - 1] in "eao" else 0.9, "silent")
            elif c in "عءئؤأ": go(j, 0.4, "silent")
            elif i and t[i - 1] == c: go(j, 0.5, "silent")
            go(j, 2.0, "miss")
    if cost[n][m] >= INF: return None, 1.0
    path = []; i, j = n, m
    while (i, j) != (0, 0):
        pi, pj, a = back[i][j]; path.append((pi, pj, a)); i, j = pi, pj
    path.reverse()
    add = [""] * n; wrong = 0; last = -1
    for i, j, a in path:
        if a in ("miss", "drop"): wrong += 1
        k = i - 1
        while k >= 0 and t[k] == ZWNJ: k -= 1
        if a == "mark" and k >= 0:
            # a silent final heh carries the sound of the letter before it: xAne = خانِه, xAneye = خانِهٔ
            if HAMZA in add[k] : continue
            add[k] += SHORT[ph[j]]
        elif a == "glide" and k >= 0 and t[k] == "ه" and end[k] and j + 1 < m and ph[j + 1] == "e": add[k] += HAMZA
        elif a == "double" and k >= 0 and SHADDA not in add[k]: add[k] = SHADDA + add[k]
        elif a == "vavo" and k >= 0 and isl[k] and i and isl[i - 1]: add[k] += DAMMA
    for k in range(n - 1):   # the ezafe of a silent heh belongs on the heh, however the alignment got there: e+ye before heh
        if add[k].count(KASRA) > 1 and t[k + 1] == "ه" and end[k + 1]: add[k] = add[k].replace(KASRA, "", 1); add[k + 1] = HAMZA
        elif len(set(add[k]) & {FATHA, DAMMA, KASRA}) > 1 or add[k].count(KASRA) > 1:   # one letter, one short vowel: keep the first
            v = next(x for x in add[k] if x in (FATHA, DAMMA, KASRA)); add[k] = (SHADDA if SHADDA in add[k] else "") + v
    letters = max(1, sum(isl)); bad = wrong / letters
    if bad > MAX_BAD: return None, bad
    if ezafe_only:
        add = [(x if end[i] and (KASRA in x or HAMZA in x) else "").replace(FATHA, "").replace(DAMMA, "").replace(SHADDA, "") for i, x in enumerate(add)]
    return "".join(c + x for c, x in zip(t, add)), bad


if __name__ == "__main__":
    T = [("روی دیوار ننویسید.", "ruye divAr nanevisid", "رویِ دیوار نَنِویسید."),
         ("کتاب بزرگ برادرم روی میزه.", "ketAb-e bozorg-e barAdaram ru-ye mize", "کِتابِ بُزُرگِ بَرادَرَم رویِ میزِه."),
         ("مشاهده اعلان‌های پیام", "moSAhedeye ?e?lAnhAye payAm", "مُشاهِدِهٔ اِعلان‌هایِ پَیام"),
         ("در دوره صنعتی", "dar doreye san?ati", "دَر دُورِهٔ صَنعَتی"),
         ("تو متوجه شدی", "to motevajjeh Sodi", "تُو مُتِوَجِّه شُدی"),
         ("نقشه گوگل", "naqSeye gugol", "نَقشِهٔ گوگُل"),
         ("زندگی شهری", "zendegiye Sahri", "زِندِگیِ شَهری"),
         ("حتی خواهر من", "hattA xAhar-e man", "حَتّی خواهَرِ مَن"),
         ("که به خانه رفت", "ke be xAne raft", "کِه بِه خانِه رَفت")]
    ok = 0
    for a, p, want in T:
        got, bad = vowelize(a, p); same = unicodedata.normalize("NFKD", got or "") == unicodedata.normalize("NFKD", want); ok += same
        print("ok " if same else "DIFF", ascii(got) if not same else "", "" if same else ascii(want), round(bad, 2))
    print(ok, "of", len(T))

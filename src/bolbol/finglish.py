#!/usr/bin/env python3
"""Finglish (Farsi typed in Latin letters) to Farsi script. Offline, CPU only, standard library only.

    from bolbol.finglish import Finglish
    f = Finglish(); r = f("ketabe man koja bood?"); r.fa, r.marked

r.fa is plain Farsi. r.marked is the same text with the short vowels the person typed written as marks, for the voice to read.
Layers, in order: (1) a hand-made Finglish bank, (2) a word list and word-pair counts learned from our pronunciation file,
(3) a small spelling model, counted from the same file, for words the list does not have.
The data is one SQLite file that comes with the model.
Command line: python3 -m bolbol.finglish "salam, chetori?"   [--bank first|prefer|off] [--json]     or pipe lines in."""
import argparse, json, math, os, re, sqlite3, sys
from collections import namedtuple
from functools import lru_cache
from pathlib import Path

DB = Path("finglish.db")
Z = "\u200c"
Result = namedtuple("Result", "fa marked words")          # words: [(typed, Farsi, which layer)]
Cand = namedtuple("Cand", "fa show ph ez cost lp src stem", defaults=(None,))     # lp: None = ask the counts, else a fixed log probability. stem: (word, cost of the ending)

# ---------- small text helpers, shared with the builder and the test ----------
def plain_fa(s):
    s = re.sub(r"[\u064b-\u0652\u0654\u0655\u0670\u0640]", "", s.replace("ي", "ی").replace("ى", "ی").replace("ك", "ک").replace("ۀ", "ه"))
    s = re.sub(r"[^\w\s\u200c]|_", " ", s); return re.sub(r"\s+", " ", re.sub(r"\s*\u200c\s*", Z, s)).strip()
def bare(s): return re.sub(r"[\s\u200c]", "", plain_fa(s))
def units(p):
    """Sounds in reading order, doubles made single, a glottal stop joined to its vowel."""
    out = []
    for c in re.sub(r"(.)\1+", r"\1", p):
        if out and out[-1] == "?" and c in "aeoAiu": out[-1] = "?" + c
        elif c == "?" and out and out[-1] in ("a", "e", "o", "A", "i", "u"): out.append("?")
        else:
            if len(out) > 1 and out[-1] == "?" and out[-2] in ("a", "e", "o", "A", "i", "u"): out[-2] += "?"; out.pop()
            out.append(c)
    if len(out) > 1 and out[-1] == "?" and out[-2] in ("a", "e", "o", "A", "i", "u"): out[-2] += "?"; out.pop()
    return out
def phon_key(p): return re.sub(r"[aeoAiu?yhIU'\-]", "", re.sub(r"(.)\1+", r"\1", p)).replace("Z", "j")

# ---------- reading the typed letters ----------
DI = {"kh": "x", "gh": "q", "sh": "S", "ch": "C", "zh": "Z", "aa": "A", "oo": "U", "ou": "U", "ee": "I", "ck": "k"}
ONE = {"w": "v", "q": "q", "x": "x", "`": "'", "’": "'", "‘": "'", "ʼ": "'", "â": "A", "ā": "A", "á": "A", "š": "S", "č": "C", "ž": "Z", "ī": "I", "ū": "U"}
def typed_units(w):
    """Every sensible way to cut a typed word into sounds; the first one is the usual reading, the rest split one pair (es-hagh, sa-at)."""
    w = w.lower(); w = re.sub(r"(.)\1\1+", r"\1\1", w); outs = []
    def cut(skip):
        o, i, k = [], 0, 0
        while i < len(w):
            d = w[i:i + 2]
            if d in DI:
                k += 1
                if k != skip: o.append(DI[d]); i += 2; continue
            o.append("s" if w[i] == "c" and w[i + 1:i + 2] in ("e", "i") else ONE.get(w[i], w[i])); i += 1
        return o, k
    a, k = cut(0); outs.append(a)
    for s in range(1, k + 1):
        b = cut(s)[0]
        if b not in outs: outs.append(b)
    if "x" in w: outs.append([y for c in a for y in (("k", "s") if c == "x" else (c,))])      # taxi
    return outs
LAST = 4.5
DROP = 2.2         # a short vowel nobody typed
SHORT, VOW = set("aeo"), set("aeoAiu")
SUB = {("a", "a"): .15, ("a", "A"): .25, ("a", "e"): 2.6, ("a", "o"): 4, ("A", "A"): 0, ("A", "a"): 1.8, ("e", "e"): 0, ("e", "a"): 2.0, ("e", "i"): 2.4, ("e", "y"): 1.5, ("i", "i"): 0, ("i", "y"): .3, ("i", "e"): 3.0,
       ("I", "i"): 0, ("I", "y"): .6, ("I", "e"): 2.5, ("y", "y"): 0, ("y", "i"): .5, ("o", "o"): 0, ("o", "u"): 1.6, ("o", "a"): 3.5, ("u", "u"): 0, ("u", "o"): .9, ("u", "v"): 1.0, ("U", "u"): 0, ("U", "o"): .9, ("U", "v"): 2.5,
       ("j", "Z"): .7, ("Z", "j"): 1.5, ("g", "q"): 1.8, ("k", "q"): 2.5, ("q", "g"): 2.5, ("k", "x"): 2.5, ("h", "x"): 2.5, ("c", "k"): .7, ("c", "s"): 1.5, ("c", "C"): 1.2, ("t", "d"): 2.5, ("d", "t"): 2.5, ("s", "z"): 2.5, ("z", "s"): 2.5,
       ("p", "b"): 3, ("b", "p"): 3, ("m", "n"): 1.0, ("n", "m"): 1.0, ("q", "k"): 3, ("s", "S"): 2.5, ("q", "x"): 3, ("'", "?"): 0, ("f", "v"): 3}
def drop_ph(p, j):      # a sound nobody typed
    c = p[j]
    if c == "?": return .12 if j else .02
    if j and p[j - 1] == c: return .1
    if c == "y": return .15 if (j and p[j - 1] in "ie") or p[j + 1:j + 2] == "i" else 1.5
    if c == "h": return 1.3
    if c in VOW and not p[j + 1:].strip("?"): return LAST       # nobody leaves out a final vowel
    return DROP - .9 * (c == "e") if c in SHORT else 4.5 if c in VOW else 4.0
def drop_ty(u, i):      # a typed letter with no sound
    c = u[i]
    if c == "'": return .3
    if i and u[i - 1] == c: return .5
    if c == "y": return .5 if i and u[i - 1] in "iI" else 1.8
    if c == "h": return 1.0 if i == len(u) - 1 and i and u[i - 1] in "eaoA" else 1.8
    if c == "v" and i and u[i - 1] == "o": return .4
    return 2.6 if c in "aeoiuAIU" else 4.0
def match(u, p, stop=9e9, back=False):
    n, m = len(u), len(p); D = [0.0]; T = []
    for j in range(m): D.append(D[j] + drop_ph(p, j))
    if back: T.append(["d"] * (m + 1))
    for i in range(n):
        a = u[i]; dt = drop_ty(u, i); E = [D[0] + dt]; t = ["i"]
        for j in range(m):
            b = p[j]; s = 0 if a == b and a != "a" else SUB.get((a, b), 9); x = D[j] + s; y = E[j] + drop_ph(p, j); z = D[j + 1] + dt
            v = x if x <= y and x <= z else y if y <= z else z; E.append(v)
            if back: t.append("s" if v == x else "d" if v == y else "i")
        D = E; T.append(t)
        if min(D) > stop: return 99.0
    return (D[m], T) if back else D[m]
def heard(u, p):
    """The word's sounds with the vowels the person typed put over the listed ones. A typed "a" can be either a or A, so there the list decides."""
    c, T = match(u, p, back=True); i, j = len(u), len(p); out = []
    while i or j:
        o = T[i][j] if i else "d"
        if o == "s":
            a, b = u[i - 1], p[j - 1]; out.append(a if a in "eo" and b in SHORT else "a" if a == "a" and b in "eo" else "o" if a in "uU" and b == "o" else b); i -= 1; j -= 1
        elif o == "d": out.append(p[j - 1]); j -= 1
        else:
            i -= 1
            if u[i] in "eo": out.append(u[i])
    return "".join(reversed(out))

# ---------- endings, for words the list does not have in this exact form ----------
def _endings():
    """typed ending -> [(kind of stem, letters, sounds, ezafe, cost)]. Kinds: C consonant, E silent final he, V other vowel, D typed without the e of the he."""
    T = {}
    def add(kind, typed, fa, ph, ez, cost):
        for t in typed.split(): T.setdefault(t, []).append((kind, fa, ph, ez, cost))
    for k in "CI":
        add(k, "am", "م", "am", 0, 3); add(k, "et at", "ت", "et", 0, 3.2); add(k, "esh ash", "ش", "eS", 0, 3); add(k, "emoon amoon emun amun", "مون", "emun", 0, 4); add(k, "etoon atoon etun atun", "تون", "etun", 0, 4)
        add(k, "eshoon ashoon eshun ashun", "شون", "eSun", 0, 4); add(k, "o", "و", "o", 0, 3.5); add(k, "amo", "مو", "amo", 0, 4.5); add(k, "eto ato", "تو", "eto", 0, 4.5); add(k, "esho asho", "شو", "eSo", 0, 4.5)
        add(k, "e", "ه", "e", 0, 3.4); add(k, "ame", "مه", "ame", 0, 5); add(k, "ete ate", "ته", "ete", 0, 5); add(k, "eshe ashe", "شه", "eSe", 0, 5); add(k, "a aa", "ا", "A", 0, 4); add(k, "aye aaye", "ای", "Aye", 1, 4.5)
        add(k, "e", "", "e", 1, 2.2); add(k, "an", "ن", "an", 0, 4); add(k, "im eem", "یم", "im", 0, 4); add(k, "in een", "ین", "in", 0, 4)
        for t, f, p in (("m", "م", "m"), ("t", "ت", "t"), ("sh", "ش", "S"), ("moon", "مون", "mun"), ("toon", "تون", "tun"), ("shoon", "شون", "Sun"), ("ro", "رو", "ro"), ("sho", "شو", "So"), ("to", "تو", "to"), ("mo", "مو", "mo")): add(k, "a" + t, "ا" + f, "A" + p, 0, 7)
    add("C", "i ee y", "ی", "i", 0, 3); add("I", "ye", "", "ye", 1, 2.2); add("I", "ye", "ه", "ye", 0, 3.4); add("C", "ie iye", "یه", "iye", 0, 5)
    for k in "CIEV":
        j = Z + "ها"; add(k, "ha haa", j, "hA", 0, 3); add(k, "haye", j + "ی", "hAye", 1, 3.3); add(k, "ro", "رو", "ro", 0, 6); add(k, "tar", Z + "تر", "tar", 0, 4); add(k, "tarin", Z + "ترین", "tarin", 0, 4.5)
        for t, f, p in (("m", "م", "m"), ("t", "ت", "t"), ("sh", "ش", "S"), ("moon", "مون", "mun"), ("toon", "تون", "tun"), ("shoon", "شون", "Sun"), ("ro", "رو", "ro"), ("i", "یی", "i")): add(k, "ha" + t, j + f, "hA" + p, 0, 5)
    for k in "EV":
        add(k, "m", "م" if k == "V" else Z + "م", "m", 0, 3); add(k, "t", "ت" if k == "V" else Z + "ت", "t", 0, 3.4); add(k, "sh", "ش" if k == "V" else Z + "ش", "S", 0, 3.2); add(k, "st", "ست" if k == "V" else Z + "ست", "st", 0, 4)
        add(k, "moon mun", "مون" if k == "V" else Z + "مون", "mun", 0, 4); add(k, "toon tun", "تون" if k == "V" else Z + "تون", "tun", 0, 4); add(k, "shoon shun", "شون" if k == "V" else Z + "شون", "Sun", 0, 4)
        add(k, "ye", "ی" if k == "V" else "", "ye", 1, 2.2); add(k, "i yi", "یی" if k == "V" else Z + "ای", "i", 0, 4)
    add("V", "mo", "مو", "mo", 0, 4.5); add("V", "to", "تو", "to", 0, 4.5); add("V", "sho", "شو", "So", 0, 4.5)
    add("D", "am", Z + "ام", "am", 0, 4.5); add("D", "at", Z + "ات", "at", 0, 4); add("D", "ash", Z + "اش", "aS", 0, 4); add("D", "amoon", Z + "مون", "amun", 0, 5); add("D", "atoon", Z + "تون", "atun", 0, 5); add("D", "i", Z + "ای", "i", 0, 7); add("D", "ast", Z + "ست", "ast", 0, 4)
    return T
END = _endings()
PERSON = {"am": ("م", "am"), "i": ("ی", "i"), "ee": ("ی", "i"), "e": ("ه", "e"), "im": ("یم", "im"), "in": ("ین", "in"), "id": ("ید", "id"), "an": ("ن", "an"), "and": ("ند", "and"), "ad": ("د", "ad")}      # mikonam, mikoni, mikone

# ---------- the converter ----------
class Finglish:
    SURE, NEW, SP, END, TWO, K, HEAD, KNOWN, UNSEEN = 3.0, -17.0, .6, 3.0, 7.0, 20000, 3.0, .6, .3      # when to try the spelling model, how rare a new word is, weight of its score, cost of a new ending
    A, B, PH = 4.0, .9, .8         # weights: sound mismatch, word counts, how usual the pronunciation is
    def __init__(self, db=DB, bank="prefer", context=True, endings=True, speller=True, fallback=None):
        """bank: "first" = a card always wins; "prefer" = a one-word card inside a longer sentence gets a head start but
        the sentence can overrule it (bad is باد on a card, but also بد and بعد); False = off, for honest testing."""
        self.mode = "first" if bank is True else bank
        self.q = sqlite3.connect(f"file:{db}?mode=ro", uri=True, check_same_thread=False); m = dict(self.q.execute("select k,v from meta"))
        self.T, self.lines = int(m["tokens"]), int(m["lines"]); self.context, self.endings, self.speller, self.fallback = context, endings, speller, fallback
        self.uni = lru_cache(100000)(lambda w: self.q.execute("select n,kinds from uni where w=?", (w,)).fetchone() or (0, 0))
        self.big = lru_cache(200000)(lambda a, b: (self.q.execute("select n from big where a=? and b=?", (a, b)).fetchone() or (0,))[0])
        self.bucket = lru_cache(20000)(lambda k: self.q.execute("select fa,show,ph,ez,n from lex where key=? order by n desc limit 500", (k,)).fetchall())
        self.total = lru_cache(50000)(lambda f, e: self.q.execute("select sum(n) from lex where fa=? and ez=?", (f, e)).fetchone()[0] or 1)
        self.gram = lru_cache(100000)(lambda c: dict(self.q.execute("select g,n from gram where ctx=?", (c,)).fetchall()))
        self.after = lru_cache(50000)(lambda w: (self.q.execute("select n from after where w=?", (w,)).fetchone() or (0,))[0]); self.EZ = int(m["ez"])
        self.words = lru_cache(20000)(self._words); self.bank = {}
        if bank: self.load_bank(self.q.execute("select fg,fa,said from bank order by idx").fetchall())
    # layer 1
    @staticmethod
    def typed_key(s): return tuple(re.findall(r"[^\W\d_]+(?:'[^\W\d_]+)*", s.lower().replace("’", "'")))
    @staticmethod
    def rough(ws): return tuple(re.sub(r"(.)\1+", r"\1", "".join(typed_units(w)[0]).replace("U", "u").replace("I", "i").replace("'", "")) for w in ws)      # khoone = khune = xoone
    def load_bank(self, rows):
        self.bank = {}
        for fg, fa, said in rows: self.bank.setdefault(self.typed_key(fg), []).append((fa, said))
        self.near = {}
        for k in self.bank: self.near.setdefault(self.rough(k), []).append(k)
        self.near = {k: self.bank[v[0]] for k, v in self.near.items() if len({x[0] for y in v for x in self.bank[y]}) == 1}      # only when the cards agree
        self.longest = max(map(len, self.bank), default=0)
    # layer 2
    def _list(self, w, top=14, stop=4.2):
        best = {}
        U = typed_units(w)
        for k, u in enumerate(U):
            key = phon_key("".join(u).replace("c", "k"))
            for alt in {key} | ({key.replace("k", "C", 1)} if "c" in u else set()):
                for fa, show, ph, ez, n in self.bucket(alt):
                    c = match(u, ph, stop) + (0 if not k else .1 if len(u) > len(U[0]) and "A" in U[0] else .5)
                    if c > stop: continue
                    e = c * self.A - self.PH * math.log(n / self.total(fa, ez))
                    if (fa, ez) not in best or e < best[fa, ez].cost: best[fa, ez] = Cand(fa, show, ph, ez, e, None, "list")
        return sorted(best.values(), key=lambda c: c.cost - .8 * math.log(self.uni(c.fa + "+" * c.ez)[0] + 1))[:top]
    def _ended(self, w):
        out = {}
        for i in range(max(2, len(w) - 7), len(w)):
            for kind, fa, ph, ez, cost in END.get(w[i:], ()):
                stem = w[:i] + ("e" if kind == "D" else "")
                for s in self.words(stem, False):
                    if s.ez or s.src != "list" or s.cost > 4: continue
                    he = s.fa.endswith("ه") and s.ph.endswith("e"); k = "E" if he else "I" if s.ph[-1] == "i" else "V" if s.ph[-1] in "Auo" else "C"
                    if k != ("E" if kind == "D" else kind): continue
                    new = s.fa + fa.replace(Z, ""); n = self.uni(s.fa)[0]
                    if n < 3: continue
                    lp = math.log(n / self.T) - cost - self.END; other = self.q.execute("select 1 from lex where fa=? and ez=? limit 1", (new, ez)).fetchone()      # listed, but said another way: those counts are not this word's
                    known = 0 if other else self.uni(new + "+" * ez)[0]
                    c = Cand(new, s.show + fa, (s.ph[:-1] if kind == "D" else s.ph) + ph, ez, s.cost, -99 if other else None, "ending", (s.fa, cost + self.END)); v = c.cost - max(lp, math.log((known + .05) / self.T))
                    if (new, ez) not in out or v < out[new, ez][0]: out[new, ez] = (v, c)
        m = re.fullmatch(r"((?:ne?mi|mi|be|bi|na)\w+?)(and|am|ee|im|in|id|an|ad|i|e)", w)      # a listed verb in another person
        if m:
            fa, ph = PERSON[m[2]]
            for e2 in ("am", "i", "e", "im", "in", "an", "and", "ad"):
                f2, p2 = PERSON[e2]
                if f2 == fa: continue
                for s in self.words(m[1] + e2, False):
                    n = self.uni(s.fa)[0]
                    if s.ez or s.cost > 5 or n < 2 or not s.fa.endswith(f2) or not s.ph.endswith(p2) or not re.match(r"ne?mi|be|bi|na", s.ph): continue
                    new = s.fa[:-len(f2)] + fa; v = s.cost - math.log(n / self.T) + 4
                    if (new, 0) not in out or v < out[new, 0][0]: out[new, 0] = (v, Cand(new, s.show[:-len(f2)] + fa, s.ph[:-len(p2)] + ph, 0, s.cost, None, "verb", (s.fa, 4.0)))
        return [c for _, c in sorted(out.values(), key=lambda x: x[0])[:10]]
    def _two(self, w):
        """Two listed words typed as one: lakposht, tahchin."""
        out = []
        for i in range(2, len(w) - 1):
            if w[i - 1:i + 1] in DI or w[i] in "aeiou": continue
            a, b = ([x for x in self.words(p, False) if x.src == "list" and not x.ez and x.cost < 3 and self.uni(x.fa)[0] > 4][:4] for p in (w[:i], w[i:]))
            for x in a:
                for y in b: out.append(Cand(x.fa + y.fa, x.show + Z + y.show, x.ph + y.ph, 0, x.cost + y.cost, math.log(self.uni(x.fa)[0] / self.T) + math.log(self.uni(y.fa)[0] / self.T) - self.TWO, "two words"))
        return sorted(out, key=lambda c: c.cost - c.lp)[:4]
    # layer 3
    def spell(self, w, top=3, beam=24):
        """Spell an unknown word from counts of which letters write which sound, up to four steps of memory."""
        res = {}
        for u in typed_units(w)[:2]:
            B = [(0.0, ("^",) * 4, "", "")]
            for i in range(len(u)):
                a = u[i]; N = {}
                sounds = {"a": (("a", .1), ("A", .3)), "A": (("A", 0),), "e": (("e", 0),), "i": (("i", 0), ("y", .6)), "I": (("i", 0),), "o": (("o", 0),), "u": (("u", 0), ("o", 1.2)), "U": (("u", 0),), "c": (("k", .3),), "j": (("j", 0), ("Z", 1.5)), "w": (("v", 0),)}.get(a, ((a, 0),))
                if a == "'" or (i and u[i - 1] == a and a not in VOW):
                    continue
                for c0, ctx, fa, ph in B:
                    for s, sc in sounds:
                        for v, vc in (((s, 0), ("?" + s, .3), (s + "?", 1.0)) if s in VOW else ((s, 0),)):
                            for g, p in self._next(ctx, v):
                                x = (c0 + sc + vc - math.log(p), ctx[1:] + (g,), fa + g.split(":", 1)[1], ph + v); k = (x[1], x[2])
                                if k not in N or x[0] < N[k][0]: N[k] = x
                if not N: B = []; break
                B = sorted(N.values())[:beam]
            for c, ctx, fa, ph in B:
                c -= math.log(dict(self._next(ctx, "$")).get("$", 1e-4))
                if fa and (fa not in res or c < res[fa][0]): res[fa] = (c, ph)
        return [Cand(fa, fa, ph, 0, c * (self.KNOWN if self.uni(fa)[0] else self.SP), None if self.uni(fa)[0] else self.NEW, "spelled") for fa, (c, ph) in sorted(res.items(), key=lambda x: x[1][0])[:top]]
    @lru_cache(100000)
    def _next(self, ctx, s):
        P = {}
        for o in range(0, 5):       # Witten-Bell backoff, short memory to long
            d = self.gram(" ".join(ctx[4 - o:])); 
            if not d: break
            n, k = sum(d.values()), len(d); lam = n / (n + 2 * k)
            for g in set(P) | {g for g in d if g == s or g.startswith(s + ":")}: P[g] = (1 - lam) * P.get(g, 1e-6) + lam * d.get(g, 0) / n
        return tuple((g, p) for g, p in P.items() if p > 1e-7)
    def _words(self, w, full=True):
        c = self._list(w)
        if not full: return c
        if self.endings:
            have = {(x.fa, x.ez): x for x in c}
            for x in self._ended(w):
                y = have.get((x.fa, x.ez))
                if y: c[c.index(y)] = y._replace(stem=x.stem)
                if not y or x.cost < y.cost - 2: c.append(x)
        if not c or min(x.cost for x in c) > self.SURE:
            if self.fallback: c = c + [Cand(f, f, "", 0, 1.0 + i, None if self.uni(f)[0] else -15.5, "elektito") for i, f in enumerate(self.fallback(w))]
            elif self.speller: c = c + self._two(w) + self.spell(w)
        return c or [Cand(w, w, "", 0, 0, -20, "as typed")]
    def lp(self, prev, c):          # a word with a new ending is at least as likely as its stem here, less the cost of the ending
        x = c.lp if c.lp is not None else self._lp(prev, c.fa + "+" * c.ez)
        if not c.stem: return x
        # but a common stem whose new form was never seen is evidence against the form: dar + am is not daram
        seen = 0 if c.lp is not None else self.uni(c.fa + "+" * c.ez)[0]; over = math.log((self.uni(c.stem[0])[0] + .05)) - c.stem[1] - math.log(seen + self.UNSEEN)
        return max(x, self._lp(prev, c.stem[0]) - c.stem[1] - max(0, over))
    @lru_cache(200000)
    def _lp(self, prev, tok):
        u = (self.uni(tok)[0] + .05) / self.T
        if not self.context or prev is None: return math.log(u)
        a, kinds = self.uni(prev)
        if prev[-1] == "+": u = (self.after(tok) + self.K * u) / (self.EZ + self.K)      # what follows an ezafe is mostly nouns and adjectives
        if not a: return math.log(u)
        lam = a / (a + kinds) if kinds else 0; return math.log((1 - lam) * u + lam * self.big(prev, tok) / a)
    def end_lp(self, c):            # an ezafe has to lead somewhere, so it is rare at the end or before a comma
        return -14.0 if c.ez else -1.0
    def decode(self, toks):
        """toks: [(typed word, 1 if punctuation follows, 2 if a number does)] -> best candidate per word (Viterbi over word pairs)"""
        B = {("<s>", None): (0.0, [])}
        for w, stop in toks:
            N = {}
            for c in (w if isinstance(w, list) else self.words(w)):
                t = c.fa + "+" * c.ez; best = None
                for (p, _), (s, path) in B.items():
                    v = s + c.cost - self.B * self.lp(p, c)
                    if best is None or v < best[0]: best = (v, path)
                v = best[0] - (self.end_lp(c) if stop == 1 else 3.0 * c.ez if stop else 0)
                if (t, c.ph) not in N or v < N[t, c.ph][0]: N[t, c.ph] = (v, best[1] + [c])
            B = dict(sorted(N.items(), key=lambda x: x[1][0])[:16])
        return min(B.values(), key=lambda x: x[0])[1] if toks else []
    def __call__(self, text, linked=()):
        """linked: which words, counted from 0, were typed with a linking e (ketab-e)."""
        text = re.sub(r"(?<=[a-z])-(?=(?:e|ye|ha|haye|am|at|et|ash|esh|i)\b)", "", text, flags=re.I)      # khoone-ye ma
        parts = re.findall(r"\S+@\S+|(?:https?://|www\.)\S+|\w+\.(?:com|org|net|ir)\b\S*|[^\W\d_]+(?:['’`‘ʼ][^\W\d_]+)*|\d+|\s+|.", text, re.S)
        W = [i for i, p in enumerate(parts) if re.fullmatch(r"[^\W\d_]+(?:['’`‘ʼ][^\W\d_]+)*", p) and re.search("[A-Za-zâāáščžīūšá]", p)]
        out, mark, src = list(parts), list(parts), {}; low = [parts[i].lower().replace("’", "'").strip("'") for i in W]; seg = {}
        def joined(a, b): return all(parts[k].isspace() or parts[k] in "-,!?.'" for k in range(W[a] + 1, W[b]) if k not in W)
        i = 0; rgh = self.rough(low) if self.bank else ()
        while self.bank and i < len(W):        # the hand-made cards first, longest match first
            for n in range(min(self.longest, len(W) - i), 0, -1):
                hit = self.bank.get(tuple(low[i:i + n])) or self.near.get(tuple(rgh[i:i + n]))
                if hit and joined(i, i + n - 1): seg[i] = (n, hit); i += n - 1; break
            i += 1
        toks, at, i = [], [], 0
        while i < len(W):
            j = i
            if i in seg:
                n, hit = seg[i]; j = i + n - 1; cs = []
                for fa, said in hit:
                    f = re.sub(r"\s+", " ", re.sub(r"[؟?!.،]+$", "", fa)).strip(); cs.append(Cand(bare(f) if n == 1 else bare(f.split()[-1]), f, "", 0, 0, None, "name" if said == "-" else "bank"))      # name: a brand, whose English spelling says little about its vowels
                if n == 1 and self.mode == "prefer" and len(W) > 1:
                    own = {x.fa for x in cs}; o = self.words(low[i]); lo = min(x.cost for x in o)
                    if cs[0].src == "name": o = [x for x in o if x.fa not in own]; lo -= self.HEAD
                    cs = [x._replace(cost=min(x.cost, lo) - self.HEAD) if x.fa in own and not x.ez else x for x in o] + [x._replace(cost=lo - self.HEAD) for x in cs if x.fa not in {y.fa for y in o if not y.ez}]
                w = cs
            else:
                w = low[i]
                if w in ("mi", "nemi") and i + 1 < len(W) and i + 1 not in seg and parts[W[i] + 1:W[i + 1]] in ([" "], ["-"]): w += low[i + 1]; j = i + 1
            nxt = parts[W[j] + 1:W[j + 1]] if j + 1 < len(W) else ["."]
            toks.append((w, 2 if nxt[1:2] and nxt[1].isdigit() else any(not x.isspace() and x != "-" for x in nxt))); at.append((i, j)); i = j + 1
        res = self.decode(toks); words = []
        for c, (i, j) in zip(res, at):
            typed = "".join(parts[W[i]:W[j] + 1])
            for k in range(W[i], W[j] + 1): out[k] = mark[k] = ""
            out[W[i]] = c.show; mark[W[i]] = re.sub(r"([\u064b-\u0655])\1", r"\1", self.marks(low[i:j + 1], c)); words.append((typed, c.show, c.src))
            if j in linked and mark[W[i]][-1:] not in "\u0650\u0654": mark[W[i]] += "\u0654" if low[j][-1] == "e" and mark[W[i]][-1] == "ه" else "\u0650"
        P = str.maketrans("?,;", "؟،؛"); fin = lambda ps: "".join(p.translate(P) if len(p) == 1 and k not in W else p for k, p in enumerate(ps)).strip()
        return Result(fin(out), fin(mark), words)
    def marks(self, typed, c):
        """Write the typed short vowels as marks. A word whose sounds and letters disagree stays unmarked."""
        from .vowels import vowelize
        if c.src == "bank":
            ws = c.show.split(" ")
            if len(ws) != len(typed): return c.show
            return " ".join(self._bank_mark(t, f) for t, f in zip(typed, ws))
        if not c.ph: return c.show
        w = "".join(typed); u = min(typed_units(w), key=lambda x: match(x, c.ph)); return vowelize(c.show, heard(u, c.ph))[0] or c.show
    def _bank_mark(self, t, fa):
        from .vowels import vowelize
        b = bare(fa); c = [x for x in self._list(t) + self._ended(t) if x.fa == b]
        if not c: return fa
        ph = min(c, key=lambda x: x.cost).ph; u = min(typed_units(t), key=lambda x: match(x, ph)); return vowelize(fa, heard(u, ph))[0] or fa

def main():
    a = argparse.ArgumentParser(description="Finglish to Farsi script"); a.add_argument("text", nargs="*"); a.add_argument("--bank", choices=("first", "prefer", "off"), default="prefer", help="the hand-made cards: always win, get a head start, or left out"); a.add_argument("--json", action="store_true")
    o = a.parse_args(); f = Finglish(bank=False if o.bank == "off" else o.bank)
    for l in ([" ".join(o.text)] if o.text else sys.stdin):
        r = f(l.rstrip("\n")); print(json.dumps(r._asdict(), ensure_ascii=False) if o.json else r.fa + "\n" + r.marked)
if __name__ == "__main__": main()

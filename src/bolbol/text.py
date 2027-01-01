"""Text to pronunciation: Finglish to Farsi, numbers to words, letters to sounds, then a list of known fixes."""
import json
import re
from pathlib import Path

SYMBOLS = ["_", "^", "$", " ", ",", ".", "!", "Q", "-"] + list("aAeiouy?bptjCxdrzZsSqfkglmnvh")
LETTER_ID = {c: i + 1 for i, c in enumerate(SYMBOLS)}
FORMAL = {"در", "مات", "با", "و", "از"}  # after these, "بهت" is boht (astonishment), not behet (to you)

ONES = "صفر یک دو سه چهار پنج شش هفت هشت نه".split()
TEENS = "ده یازده دوازده سیزده چهارده پونزده شونزده هفده هجده نوزده".split()
TENS = ["", "", "بیست", "سی", "چهل", "پنجاه", "شصت", "هفتاد", "هشتاد", "نود"]
HUNDREDS = ["", "صد", "دویست", "سیصد", "چهارصد", "پونصد", "ششصد", "هفتصد", "هشتصد", "نهصد"]
LATIN = "A-Za-zÀ-ÖØ-öø-žʼ"  # plain letters, and ones with accents: ketâb, šab
MARKS = "\u064b-\u0652\u0654"
SCALES = [(10**9, "میلیارد"), (10**6, "میلیون"), (1000, "هزار")]


def key(word):
    word = word.replace("ي", "ی").replace("ك", "ک")
    return re.sub(r"[\u064b-\u0670]|[^\w\u200c]|_", "", word).replace("\u200c", "")


def number(n):
    """412 to چهارصد و دوازده."""
    if n == 0:
        return ONES[0]
    parts = []
    for value, name in SCALES:
        if n >= value:
            count, n = divmod(n, value)
            parts.append(name if count == 1 and value == 1000 else f"{number(count)} {name}")
    if n >= 100:
        parts.append(HUNDREDS[n // 100])
        n %= 100
    if n >= 20:
        parts.append(TENS[n // 10])
        n %= 10
    if n >= 10:
        parts.append(TEENS[n - 10])
    elif n:
        parts.append(ONES[n])
    return " و ".join(parts)


def clean(text):
    """One spelling for each letter, and numbers, times, and percents as words."""
    text = text.translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789"))

    def clock(m):
        hour, minute = int(m[1]), int(m[2])
        if hour > 24 or minute > 59:
            return m[0]
        tail = {0: "", 15: " و ربع", 30: " و نیم"}.get(minute, f" و {number(minute)} دقیقه")
        return number(hour) + tail

    def digits(m):
        s = re.sub("[,٬]", "", m[0])
        if len(s) > 12 or (len(s) > 1 and s[0] == "0"):  # phone numbers and codes, digit by digit
            return " ".join(ONES[int(c)] for c in s)
        return number(int(s))

    text = re.sub(r"(?<![\d:])(\d{1,2}):(\d{2})(?![\d:])", clock, text)
    text = re.sub(r"(?<![\d./-])(\d{1,4})([/-])(\d{1,2})\2(\d{1,4})(?![\d/-])", lambda m: f"{int(m[1])} {int(m[3])} {int(m[4])}", text)  # dates
    text = re.sub(r"(?<![\w.-])[-−](?=\d)", "منفی ", text)
    text = re.sub(r"(?<![\d.])(\d+)[.٫](\d+)(?![\d.])", r"\1 ممیز \2", text)
    text = re.sub(r"(\d)\s*[%٪]", r"\1 درصد", text)
    text = re.sub(r"\d{1,3}(?:[,٬]\d{3})+|\d+", digits, text)
    text = text.replace("ي", "ی").replace("ى", "ی").replace("ك", "ک").replace("ـ", "")
    for written, said in (("پانزده", "پونزده"), ("شانزده", "شونزده"), ("پانصد", "پونصد"), ("خانه", "خونه")):
        text = text.replace(written, said)
    return re.sub(r"\s+", " ", text).strip()


def sentences(text, longest=130):
    """Short pieces the voice can say in one breath, cut at sentence ends, then commas, then spaces."""
    pieces = [p.strip() for p in re.split(r"(?<=[.!?؟…])\s+|\n+", text) if p.strip()]
    out = []
    for piece in pieces:
        while len(piece) > longest:
            cut = max(piece.rfind(c, 30, longest) for c in "،,؛;:")
            cut = cut if cut > 0 else piece.rfind(" ", 30, longest)
            cut = cut if cut > 0 else longest
            out.append(piece[: cut + 1].strip())
            piece = piece[cut + 1 :].strip()
        if piece:
            out.append(piece)
    return [p for p in out if key(p)]


class Reader:
    """Turns a sentence, in Farsi or Finglish, into the sounds the voice reads."""

    def __init__(self, folder):
        folder = Path(folder)
        self.folder = folder
        fixes = json.loads((folder / "corrections.json").read_text(encoding="utf-8"))
        self.phrases = {tuple(k): v for k, v in fixes["phrases"]}
        self.words, self.always = fixes["words"], fixes["always"]
        self._finglish = self._model = self._tokenizer = None

    def farsi(self, text, marked=False):
        """Finglish parts become Farsi. Farsi parts stay as they are. marked: keep the short vowels the person typed."""
        if not re.search(f"[{LATIN}]", text):
            return text
        if self._finglish is None:
            from .finglish import Finglish

            self._finglish = Finglish(self.folder / "finglish.db", bank="prefer")
        run = rf"[{LATIN}][{LATIN}'’]*(?:[ ,\-]+[{LATIN}][{LATIN}'’]*)*"
        text = re.sub(rf"(?<=[{LATIN}])-ye(?= +[{LATIN}])", "ye", text)  # a typed linking e: khoone-ye man

        def convert(m):
            words = re.split(r"[ ,\-]+", re.sub(r"-e(?= )", "+", m[0]))  # gilas-e
            linked = {i for i, w in enumerate(words) if w.endswith("+")}
            result = self._finglish(re.sub(r"-e(?= )", "", m[0]), linked)
            return result.marked if marked else result.fa

        return re.sub(run, convert, text).replace("?", "؟")

    def sounds(self, text):
        import torch

        if self._model is None:
            from transformers import AutoTokenizer, T5ForConditionalGeneration
            from transformers.utils import logging

            logging.set_verbosity_error()  # its notes about this file are harmless
            logging.disable_progress_bar()

            self._tokenizer = AutoTokenizer.from_pretrained(self.folder / "pronounce")
            self._model = T5ForConditionalGeneration.from_pretrained(self.folder / "pronounce", dtype=torch.float32).eval()
        batch = self._tokenizer([text], return_tensors="pt")
        with torch.no_grad():
            out = self._model.generate(**batch, num_beams=4, max_new_tokens=400)
        return self.fix(text, self._tokenizer.decode(out[0], skip_special_tokens=True).strip())

    def fix(self, text, sounds):
        """Known mistakes, word by word, then whole phrases. If the words don't line up, the tool's answer stands."""
        written = [w for w in text.split() if key(w)]
        said = sounds.replace("-", "").split()
        if len(written) != len(said):
            return " ".join(said)
        keys = [key(w) for w in written]
        for i, (word, k) in enumerate(zip(written, keys)):
            for letter, two, one in (("ش", "sh", "S"), ("ژ", "zh", "Z"), ("چ", "ch", "C"), ("خ", "kh", "x")):
                if letter in word and not (letter == "ش" and "سه" in word):
                    said[i] = said[i].replace(two, one)
            if re.match("(ن|می)?رفت", k):  # raftam (I went), which the tool often reads as roftam
                said[i] = said[i].replace("roft", "raft")
            if re.search("ه\u200cست\\W*$", word) and said[i].endswith("est"):  # khastast (is tired), not khastest
                said[i] = said[i][:-3] + "ast"
            if k in self.always and not (k == "بهت" and i and keys[i - 1] in FORMAL):
                if said[i] not in (self.always[k], self.always[k] + "e", self.always[k] + "ye"):
                    said[i] = self.always[k]
            if k in self.words and "\u200c" not in word:
                linked = said[i].endswith("e") and not self.words[k].endswith("e")
                said[i] = self.words[k] + ("e" if linked else "")
        for phrase, right in self.phrases.items():
            for i in range(len(keys) - len(phrase) + 1):
                if tuple(keys[i : i + len(phrase)]) == phrase:
                    said[i : i + len(phrase)] = right
        return " ".join(said)

    def script(self, text):
        """The numbers the voice model reads, with commas and the end mark taken from the text."""
        said = self.sounds(text).split()
        written = [w for w in text.split() if key(w)]
        tail = text[-3:]
        end = "Q" if re.search("[؟?]", tail) else "!" if "!" in tail else "."
        if len(written) == len(said):
            said = [s[:-1] if s.endswith("?") and w[-1] in "؟?" else s for s, w in zip(said, written)]
            last = len(said) - 1
            said = [s + ("," if w[-1] in "،,؛:" and i < last else "") for i, (s, w) in enumerate(zip(said, written))]
        elif end == "Q" and said and said[-1].endswith("?"):
            said[-1] = said[-1][:-1]
        line = "^" + " ".join(s for s in said if s) + end + "$"
        return [LETTER_ID[c] for c in line if c in LETTER_ID]

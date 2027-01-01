"""The large voice. Built on Chatterbox Multilingual by Resemble AI (MIT), with its hidden watermark kept on."""
import json
import re
from pathlib import Path
from unicodedata import normalize

import torch
from safetensors.torch import load_file

from .text import Reader
from .vowels import vowelize

RATE = 24000
LETTERS = r"\u0621-\u064A\u066E-\u06D3"
MARKS = r"\u064B-\u0652"


def best_device():
    if torch.cuda.is_available():
        return "cuda"
    return "mps" if torch.backends.mps.is_available() else "cpu"


def spoken(text):
    """Two words said differently from how they're written: نان is noon, and کف in "kaf kardam" is closer to keyf."""
    edge = f"(?<![{LETTERS}\u200c{MARKS}])"
    text = re.sub(rf"{edge}نان(?![{LETTERS}])", "نون", text)
    return re.sub(rf"{edge}ک\u064E?ف(?=\s+ک\u064E?ر\u0652?د)", "کِیف", text)


def keep_typed(text, marked):
    """A vowel the person typed wins over the tool's guess: kashti, koshti, and keshti share one spelling."""
    split = lambda t: re.findall(rf"[^{MARKS}\u0654][{MARKS}\u0654]*", t)
    typed, guessed = split(text), split(marked)
    if [c[0] for c in typed] != [c[0] for c in guessed]:
        return marked
    return "".join(t if len(t) > 1 else g for t, g in zip(typed, guessed))


class VowelReader(Reader):
    """Large reads Farsi script with the vowels marked. A bigger pronunciation tool works them out."""

    PROMPT = "Convert this Persian sentence to phonemes (Repr. 1 with -e/-ye ezafe):\n{text}\nPhonemes:"

    def sounds(self, text):
        if self._model is None:
            from transformers import AutoModelForCausalLM, AutoTokenizer
            from transformers.utils import logging

            logging.set_verbosity_error()  # its notes about this file are harmless
            logging.disable_progress_bar()

            self._tokenizer = AutoTokenizer.from_pretrained(self.folder / "pronounce")
            self._model = AutoModelForCausalLM.from_pretrained(self.folder / "pronounce", dtype=torch.float32).eval()
        batch = self._tokenizer([self.PROMPT.format(text=text)], return_tensors="pt")
        with torch.no_grad():
            out = self._model.generate(**batch, do_sample=False, max_new_tokens=400, pad_token_id=self._tokenizer.eos_token_id)
        said = self._tokenizer.decode(out[0, batch["input_ids"].shape[1] :], skip_special_tokens=True)
        return self.fix(text, said.strip().split("\n")[0])

    def farsi(self, text, marked=True):
        return super().farsi(text, marked)

    def script(self, text):
        """The sentence with its vowels marked, or as it was if the sounds and the letters don't line up."""
        return spoken(keep_typed(text, vowelize(text, self.sounds(re.sub(f"[{MARKS}\u0654]", "", text)))[0] or text))


class LargeEngine:
    def __init__(self, folder, device=None):
        import perth
        from chatterbox.models.s3gen import S3Gen
        from chatterbox.models.t3 import T3
        from chatterbox.models.t3.modules.t3_config import T3Config
        from tokenizers import Tokenizer

        folder = Path(folder)
        self.device = device or best_device()
        self.settings = json.loads((folder / "config.json").read_text())
        self.tokenizer = Tokenizer.from_file(str(folder / "letters.json"))
        weights = {k: v.float() if v.is_floating_point() else v for k, v in load_file(folder / "model.safetensors").items()}
        part = lambda name: {k[len(name) :]: v for k, v in weights.items() if k.startswith(name)}
        self.speech = T3(T3Config(text_tokens_dict_size=self.settings["letters"]))
        self.speech.load_state_dict(part("speech."), strict=True)
        self.sound = S3Gen()
        missing, extra = self.sound.load_state_dict(part("sound."), strict=False)
        if extra or any(not k.startswith(("tokenizer.", "speaker_encoder.")) for k in missing):
            raise ValueError("this model file doesn't match this version of bolbol")
        # These two only read new voice clips. Chatterbox still asks the first one which chip it's on.
        self.sound.speaker_encoder, self.sound.tokenizer = None, torch.nn.Linear(1, 1)
        self.voices = part("voice.")
        if perth.PerthImplicitWatermarker is None:  # perth hides a failed import
            raise RuntimeError('The watermark part is missing. Run: pip install "setuptools<81"')
        self.watermark = perth.PerthImplicitWatermarker()
        for model in (self.speech, self.sound):
            model.to(self.device).eval().requires_grad_(False)

    def add_voice(self, path):
        """Takes in a voice file made with bolbol-voice."""
        parts = load_file(str(path))
        if set(parts) != {f"voice.{k}" for k in ("speaker", "rhythm", "clip_tokens", "clip_sound", "timbre")}:
            raise ValueError(f"{path} isn't a Bolbol voice file")
        self.voices |= {"own" + k[len("voice") :]: v for k, v in parts.items()}
        return "own"

    def encode(self, script):
        script = " ".join(script.split()).replace("...", ", ").replace("…", ", ").replace(":", ",").replace(";", ", ")
        if script[-1] not in ".!?؟؛-,":
            script += "."
        ids = self.tokenizer.encode("[fa]" + normalize("NFKD", script.lower()).replace(" ", "[SPACE]")).ids
        hp = self.speech.hp
        return torch.tensor([[hp.start_text_token, *ids, hp.stop_text_token]] * 2, device=self.device)

    @torch.inference_mode()
    def speak(self, script, voice, seed=0):
        """One sentence as a row of numbers, 24,000 a second."""
        import tqdm
        from chatterbox.models.s3tokenizer import drop_invalid_tokens
        from chatterbox.models.t3.modules.cond_enc import T3Cond

        v = {k[len(voice) + 1 :]: x.to(self.device) for k, x in self.voices.items() if k.startswith(voice + ".")}
        s = self.settings
        manner = T3Cond(speaker_emb=v["speaker"], cond_prompt_speech_tokens=v["rhythm"], emotion_adv=0.5 * torch.ones(1, 1, 1, device=self.device))
        torch.manual_seed(seed)
        quiet = tqdm.tqdm.__init__
        tqdm.tqdm.__init__ = lambda bar, *a, **k: quiet(bar, *a, **{**k, "disable": True})  # Chatterbox draws a progress bar a sentence
        try:
            pieces = self.speech.inference(
                t3_cond=manner, text_tokens=self.encode(script), max_new_tokens=1000, temperature=s["temperature"],
                cfg_weight=s["guidance"], repetition_penalty=s["repetition_penalty"], min_p=0.05, top_p=1.0,
            )[0]
            clip = {
                "prompt_token": v["clip_tokens"], "prompt_token_len": torch.tensor([v["clip_tokens"].shape[1]], device=self.device),
                "prompt_feat": v["clip_sound"], "prompt_feat_len": None, "embedding": v["timbre"],
            }
            sound, _ = self.sound.inference(speech_tokens=drop_invalid_tokens(pieces).to(self.device), ref_dict=clip)
        finally:
            tqdm.tqdm.__init__ = quiet
        return torch.from_numpy(self.watermark.apply_watermark(sound[0].cpu().numpy(), sample_rate=RATE))

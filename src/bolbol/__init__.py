"""Bolbol: Farsi text to speech.

    from bolbol import Voice
    Voice().say("salam, chetori?").save("hello.wav")
"""
import os
from pathlib import Path

__version__ = "0.1.0"
SIZES = ("large", "medium")
VOICES = ("anahita", "rudaki")
RATE = 24000
PAGE = "shayanushani/bolbol-tts-persian"
NEEDED = {
    "large": ("config.json", "letters.json", "corrections.json", "finglish.db", "model.safetensors", "pronounce/model.safetensors", "pronounce/tokenizer.json"),
    "medium": ("config.json", "corrections.json", "finglish.db", "model.safetensors", "pronounce/config.json", "pronounce/model.safetensors", "pronounce/tokenizer_config.json"),
}


def find_model(size):
    """A folder set in BOLBOL_MODELS wins. Otherwise the model comes from Hugging Face, once."""
    home = os.environ.get("BOLBOL_MODELS")
    if home:
        folder = Path(home).expanduser() / size
        if not (folder / "config.json").exists():
            raise FileNotFoundError(f"no {size} model in {folder}")
        return folder
    from huggingface_hub import snapshot_download
    from huggingface_hub.errors import LocalEntryNotFoundError, RepositoryNotFoundError

    # large is the page itself, medium is a folder inside it: fetch only the one asked for
    only = {"allow_patterns": ["medium/*"]} if size == "medium" else {"ignore_patterns": ["medium/*", "samples/*"]}
    inside = "medium" if size == "medium" else "."
    try:
        try:  # already downloaded: no need to go online at all
            folder = Path(snapshot_download(PAGE, local_files_only=True)) / inside
        except Exception:
            folder = None
        if folder is None or not all((folder / name).exists() for name in NEEDED[size]):  # first time, or a download that stopped halfway
            folder = Path(snapshot_download(PAGE, **only)) / inside
        return folder
    except (LocalEntryNotFoundError, RepositoryNotFoundError):  # no such page, or no internet
        raise RuntimeError(f"Couldn't find the model page: https://huggingface.co/{PAGE}\nCheck your connection and try again.") from None


class Speech:
    """Sound you can save, or use as a row of numbers (`samples`, 24,000 a second)."""

    def __init__(self, samples):
        self.samples, self.rate = samples, RATE

    @property
    def seconds(self):
        return len(self.samples) / self.rate

    def save(self, path):
        import wave

        import numpy as np

        with wave.open(str(path), "wb") as f:
            f.setnchannels(1)
            f.setsampwidth(2)
            f.setframerate(self.rate)
            f.writeframes((np.clip(self.samples, -1, 1) * 32767).astype("<i2").tobytes())
        return Path(path)


class Voice:
    """Load once, then call say() as often as you like."""

    def __init__(self, size="large", voice="anahita"):
        if size not in SIZES:
            raise ValueError(f"size must be one of {SIZES}")
        own = str(voice).endswith(".safetensors")  # a voice made with bolbol-voice
        if own and size != "large":
            raise ValueError("your own voices only work with large")
        if own and not Path(voice).exists():
            raise FileNotFoundError(f"no voice file at {voice}")
        if not own and voice not in VOICES:
            raise ValueError(f"voice must be one of {VOICES}, or a .safetensors file made with bolbol-voice")
        folder = find_model(size)
        self.size = size
        try:
            if size == "large":
                from .large import LargeEngine as Engine, VowelReader as Reader
            else:
                from .engine import Engine
                from .text import Reader
            self.reader, self.engine = Reader(folder), Engine(folder)
            self.voice = self.engine.add_voice(voice) if own else voice
        except ModuleNotFoundError as error:
            if size == "medium":
                raise ModuleNotFoundError('Medium needs one more part. Run: pip install --no-deps "pocket-tts>=3.1,<4"') from error
            raise

    def say(self, text, seed=0):
        """Farsi, Finglish, or both, any length. The same text and seed give the same sound."""
        import numpy as np

        from .text import clean, sentences

        if self.voice not in (*VOICES, "own"):
            raise ValueError(f"voice must be one of {VOICES}")
        parts = []
        for n, line in enumerate(sentences(clean(self.reader.farsi(text)))):
            sound = tidy(self.engine.speak(self.reader.script(line), self.voice, seed + n).numpy())
            parts += [np.zeros(int(0.25 * RATE), np.float32)] * bool(parts) + [sound]
        if not parts:
            raise ValueError("there's nothing to say in that text")
        return Speech(np.concatenate(parts))


def tidy(x):
    """Trims silence, evens out loudness, and softens the first and last few milliseconds."""
    import numpy as np

    if len(x) < 480 or np.abs(x).max() < 1e-6:  # nothing to tidy
        return x.astype(np.float32)
    loud = np.flatnonzero(np.abs(x) > 0.01 * np.abs(x).max())
    x = x[max(0, loud[0] - 720) : loud[-1] + 2400].copy()
    x *= min(0.07 / (np.sqrt((x**2).mean()) + 1e-6), 0.95 / (np.abs(x).max() + 1e-6))
    edge = np.linspace(0, 1, 240, dtype=np.float32)
    x[:240] *= edge
    x[-240:] *= edge[::-1]
    return x.astype(np.float32)

"""Step 1: Turn recordings into training data.

    python train/1_prepare.py clips.csv --out data

clips.csv has three columns: file, speaker, text. One person talking in each clip, 1.5 to 14 seconds.
Drops noisy, muffled, and clipped recordings, and ones too fast or slow for their text. Works out the vowels
with Bolbol's own pronunciation step, and turns the sound into the pieces the model learns from.
Stopped halfway? Run it again, and it picks up where it left off.
"""
import argparse
import csv
import json
import re
import zlib
from collections import Counter, defaultdict
from pathlib import Path

import librosa
import numpy as np
import torch
from bolbol import find_model
from bolbol.large import VowelReader, best_device
from bolbol.newvoice import REVISION, SOURCE
from bolbol.text import clean
from huggingface_hub import hf_hub_download

RATE = 16000
PIECES = 25  # speech pieces a second
PROMPT = 6 * PIECES  # the voice example the model hears before each clip


def problem(y):
    """What's wrong with a recording, or None. These are the limits I used."""
    if not 1.5 <= len(y) / RATE <= 14:
        return "too short or too long"
    frames = y[: len(y) // 160 * 160].reshape(-1, 160)
    level = 20 * np.log10(np.sqrt((frames**2).mean(1)) + 1e-7)
    if np.percentile(level, 90) - np.percentile(level, 5) < 40:
        return "noisy, or cut too close to measure the background"
    if (np.abs(y) > 0.985).mean() > 0.001:
        return "clipped"
    blocks = y[: len(y) // 512 * 512].reshape(-1, 512) * np.hanning(512)
    power, pitch = (np.abs(np.fft.rfft(blocks)) ** 2).mean(0), np.fft.rfftfreq(512, 1 / RATE)
    highs, lows = power[pitch > 4000].sum(), power[(pitch > 100) & (pitch <= 4000)].sum()
    if 10 * np.log10(highs / (lows + 1e-12) + 1e-9) < -28:
        return "muffled"
    return None


def load_listeners(device):
    """The two parts of Chatterbox that turn a recording into speech pieces and a voice fingerprint."""
    from chatterbox.models.s3gen import S3Gen
    from chatterbox.models.voice_encoder import VoiceEncoder

    get = lambda name: torch.load(hf_hub_download(SOURCE, name, revision=REVISION), map_location="cpu", weights_only=True)
    maker, listener = S3Gen(), VoiceEncoder()
    maker.load_state_dict(get("s3gen.pt"))
    listener.load_state_dict(get("ve.pt"))
    return maker.tokenizer.to(device).eval(), listener.to(device).eval()


def make_prompts(clips):
    """6-second voice examples for each speaker. Short clips of the same person are joined."""
    prompts = defaultdict(list)
    by_speaker = defaultdict(list)
    for c in clips:
        by_speaker[c["speaker"]].append(c)
    for speaker, mine in by_speaker.items():
        group = []
        for c in mine:
            group.append(c)
            if sum(len(g["pieces"]) for g in group) >= PROMPT:
                voice = torch.stack([g["voice"] for g in group]).mean(0)
                prompts[speaker].append({
                    "pieces": torch.cat([g["pieces"] for g in group])[:PROMPT],
                    "voice": voice / voice.norm(),
                    "files": [g["file"] for g in group],
                })
                group = []
    return {s: p for s, p in prompts.items() if len(p) >= 2}  # two, so a clip never has to be its own example


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("clips", help="a .csv file with the columns file, speaker, and text")
    parser.add_argument("--out", default="data", help="folder for the training data (default: %(default)s)")
    parser.add_argument("--batch", type=int, default=200, help="clips saved at a time (default: %(default)s)")
    args = parser.parse_args()

    source, out = Path(args.clips), Path(args.out)
    (out / "parts").mkdir(parents=True, exist_ok=True)
    with open(source, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    if not rows or not {"file", "speaker", "text"} <= set(rows[0]):
        raise SystemExit(f"{source} needs the columns file, speaker, and text")

    device, reader = best_device(), VowelReader(find_model("large"))
    to_pieces, listener = load_listeners(device)
    for start in range(0, len(rows), args.batch):
        part = out / "parts" / f"{start:07d}.pt"
        if part.exists():
            continue
        kept, dropped = [], Counter()
        for row in rows[start : start + args.batch]:
            try:
                y = librosa.load(source.parent / row["file"], sr=RATE)[0]
            except Exception:
                dropped["couldn't open"] += 1
                continue
            why = problem(y)
            text = clean(row["text"]).strip()
            letters = len(re.sub(r"\W", "", text))
            if not why and not 3 <= letters / (len(y) / RATE) <= 30:
                why = "text doesn't fit the length"
            if why:
                dropped[why] += 1
                continue
            y = librosa.effects.trim(y, top_db=40)[0]
            with torch.no_grad():
                pieces, count = to_pieces.forward([y])
                voice = listener.embeds_from_wavs([y], sample_rate=RATE)[0]
            kept.append({
                "file": row["file"], "speaker": row["speaker"], "plain": text, "marked": reader.script(text),
                "pieces": pieces[0, : int(count[0])].cpu().long(), "voice": torch.as_tensor(np.asarray(voice)).float(),
                "held_out": zlib.crc32(row["file"].encode()) % 200 == 0,  # 1 in 200, never trained on
            })
        torch.save({"clips": kept, "dropped": dict(dropped)}, part.with_suffix(".tmp"))
        part.with_suffix(".tmp").rename(part)
        print(f"{min(start + args.batch, len(rows))} of {len(rows)}: kept {len(kept)}, dropped {dict(dropped)}", flush=True)

    clips, dropped = [], Counter()
    for part in sorted((out / "parts").glob("*.pt")):
        saved = torch.load(part, weights_only=True)
        clips += saved["clips"]
        dropped.update(saved["dropped"])
    prompts = make_prompts(clips)
    clips = [c for c in clips if c["speaker"] in prompts]
    torch.save({"clips": clips, "prompts": prompts}, out / "train.pt")
    hours = sum(len(c["pieces"]) for c in clips) / PIECES / 3600
    print(json.dumps({"clips": len(clips), "speakers": len(prompts), "hours": round(hours, 2), "dropped": dict(dropped)}, indent=1))
    if not clips:
        raise SystemExit("Nothing left to train on. Each speaker needs at least 12 seconds of clean speech.")


if __name__ == "__main__":
    main()

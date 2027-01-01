"""Step 2: Teach the large voice.

    python train/2_train.py data --out run

Starts from Bolbol, so it keeps what it already knows. Only the part that turns text into speech pieces learns
(536 million numbers). The part that turns pieces into sound stays as it is.
The defaults are the settings from my second stage. Stopped halfway? Run it again with the same --out.
"""
import argparse
import json
import math
import random
import time
from pathlib import Path
from unicodedata import normalize

import torch
import torch.nn.functional as F
from bolbol import find_model
from bolbol.large import best_device
from safetensors.torch import load_file, save_file


def load_model(folder, start):
    from chatterbox.models.t3 import T3
    from chatterbox.models.t3.modules.t3_config import T3Config

    letters = json.loads((folder / "config.json").read_text())["letters"]
    model = T3(T3Config(text_tokens_dict_size=letters))
    if start == "bolbol":
        weights = {k[len("speech.") :]: v.float() for k, v in load_file(folder / "model.safetensors").items() if k.startswith("speech.")}
    else:  # a Chatterbox Multilingual T3 file: it has no Farsi tag, so Farsi starts as a copy of Arabic, which shares the script
        from tokenizers import Tokenizer

        weights = load_file(start)
        arabic = Tokenizer.from_file(str(folder / "letters.json")).token_to_id("[ar]")
        for k in ("text_emb.weight", "text_head.weight"):
            if len(weights[k]) == letters - 1:
                weights[k] = torch.cat([weights[k], weights[k][arabic : arabic + 1].clone()])
    model.load_state_dict(weights)
    return model


class Batches:
    def __init__(self, data, tokenizer, hp, marked):
        self.prompts, self.tokenizer, self.hp, self.marked = data["prompts"], tokenizer, hp, marked

    def text(self, clip, rng):
        """Mostly text with the vowels marked, sometimes without, so the model can read both."""
        text = clip["marked"] if rng.random() < self.marked else clip["plain"]
        ids = self.tokenizer.encode("[fa]" + normalize("NFKD", text.lower()).replace(" ", "[SPACE]")).ids
        return torch.tensor([self.hp.start_text_token, *ids, self.hp.stop_text_token])

    def prompt(self, clip, rng):
        """Another clip of the same person, so the model learns to follow a voice and not to copy the answer."""
        return rng.choice([p for p in self.prompts[clip["speaker"]] if clip["file"] not in p["files"]])

    def make(self, clips, rng, device):
        hp, texts, prompts = self.hp, [self.text(c, rng) for c in clips], [self.prompt(c, rng) for c in clips]
        speech = [F.pad(F.pad(c["pieces"], (1, 0), value=hp.start_speech_token), (0, 1), value=hp.stop_speech_token) for c in clips]
        pad = lambda rows, value: torch.nn.utils.rnn.pad_sequence(rows, batch_first=True, padding_value=value).to(device)
        size = lambda rows: torch.tensor([len(r) for r in rows], device=device)
        return {
            "text": pad(texts, 0), "text_size": size(texts), "speech": pad(speech, hp.stop_speech_token), "speech_size": size(speech),
            "rhythm": torch.stack([p["pieces"] for p in prompts]).to(device), "voice": torch.stack([p["voice"] for p in prompts]).to(device),
        }


def loss_of(model, b):
    """How surprised the model is by each next speech piece."""
    from chatterbox.models.t3.modules.cond_enc import T3Cond

    manner = T3Cond(speaker_emb=b["voice"], cond_prompt_speech_tokens=b["rhythm"], emotion_adv=0.5 * torch.ones(len(b["voice"]), 1, 1, device=b["voice"].device))
    out = model.forward(
        t3_cond=manner, text_tokens=b["text"], text_token_lens=b["text_size"], speech_tokens=b["speech"], speech_token_lens=b["speech_size"], training=True
    )
    target = b["speech"][:, 1:].clone()  # each place predicts the piece after it
    places = torch.arange(target.shape[1], device=target.device)[None]
    target[places >= (b["speech_size"] - 1)[:, None]] = -100  # padding doesn't count
    return F.cross_entropy(out.speech_logits[:, :-1].transpose(1, 2).float(), target, ignore_index=-100)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("data", help="the folder made by 1_prepare.py")
    parser.add_argument("--out", default="run", help="folder for the result (default: %(default)s)")
    parser.add_argument("--start", default="bolbol", help="bolbol, or a Chatterbox Multilingual T3 .safetensors file")
    parser.add_argument("--passes", type=float, default=1, help="times through the data (default: %(default)s)")
    parser.add_argument("--rate", type=float, default=5e-5, help="learning rate (default: %(default)s)")
    parser.add_argument("--batch", type=int, default=2, help="clips in memory at once (default: %(default)s)")
    parser.add_argument("--gather", type=int, default=12, help="batches added up before each step (default: %(default)s, so 24 clips a step)")
    parser.add_argument("--warmup", type=int, default=60, help="steps to reach full speed (default: %(default)s)")
    parser.add_argument("--marked", type=float, default=0.7, help="share of clips read with vowels marked (default: %(default)s)")
    parser.add_argument("--save-every", type=int, default=120, help="steps between saves (default: %(default)s)")
    parser.add_argument("--steps", type=int, default=0, help="stop after this many steps instead of --passes")
    args = parser.parse_args()

    from tokenizers import Tokenizer

    folder, out, device = find_model("large"), Path(args.out), best_device()
    out.mkdir(parents=True, exist_ok=True)
    data = torch.load(Path(args.data) / "train.pt", weights_only=True)
    train = [c for c in data["clips"] if not c["held_out"]]
    held = [c for c in data["clips"] if c["held_out"]][:200]
    each = args.batch * args.gather
    total = args.steps or math.ceil(len(train) * args.passes / each)
    print(f"{len(train)} clips, {len(held)} held out, {total} steps, on {device}", flush=True)

    model = load_model(folder, args.start).to(device).train()
    batches = Batches(data, Tokenizer.from_file(str(folder / "letters.json")), model.hp, args.marked)
    learner = torch.optim.AdamW(model.parameters(), lr=args.rate, weight_decay=0.01, betas=(0.9, 0.98))
    speed = lambda s: min(1, (s + 1) / args.warmup) * max(0, 1 - s / total)  # up quickly, then down in a straight line
    schedule = torch.optim.lr_scheduler.LambdaLR(learner, speed)
    step, saved = 0, out / "resume.pt"
    if saved.exists():
        state = torch.load(saved, map_location="cpu", weights_only=True)
        model.load_state_dict(state["model"])
        learner.load_state_dict(state["learner"])
        schedule.load_state_dict(state["schedule"])
        step = state["step"]
        print("picking up at step", step, flush=True)

    def check():
        """The same held-out clips and voice examples every time."""
        if not held:
            return None
        model.eval()
        rng, losses = random.Random(7), []
        with torch.no_grad():
            for i in range(0, len(held), args.batch):
                losses.append(loss_of(model, batches.make(held[i : i + args.batch], rng, device)).item())
        model.train()
        return round(sum(losses) / len(losses), 4)

    def save():
        state = {"model": model.state_dict(), "learner": learner.state_dict(), "schedule": schedule.state_dict(), "step": step}
        torch.save(state, saved.with_suffix(".tmp"))
        saved.with_suffix(".tmp").rename(saved)

    began, first = time.time(), step
    while step < total:
        rng = random.Random(step)  # so a stopped run continues the same way
        clips = [train[i] for i in rng.choices(range(len(train)), k=each)] if len(train) < each else None
        if clips is None:
            order = list(range(len(train)))
            random.Random(step * each // len(train)).shuffle(order)
            at = step * each % len(train)
            clips = [train[order[(at + i) % len(train)]] for i in range(each)]
        heard = 0
        for i in range(0, each, args.batch):
            loss = loss_of(model, batches.make(clips[i : i + args.batch], rng, device)) / args.gather
            loss.backward()
            heard += loss.item()
        if not math.isfinite(heard):
            raise SystemExit(f"Training broke at step {step}. Run it again with a lower --rate.")
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        learner.step()
        schedule.step()
        learner.zero_grad(set_to_none=True)
        step += 1
        if device == "mps" and step % 5 == 0:
            torch.mps.empty_cache()  # clips of many lengths fill a Mac's memory otherwise
        if step % 10 == 0 or step - first <= 3 or step == total:
            line = {"step": step, "of": total, "loss": round(heard, 4), "seconds a step": round((time.time() - began) / (step - first), 2)}
            if step % args.save_every == 0 or step == total:
                line["held-out loss"] = check()
            print(json.dumps(line), flush=True)
            with open(out / "log.jsonl", "a") as log:
                log.write(json.dumps(line) + "\n")
        if step % args.save_every == 0 and step < total:
            save()
    save_file({k: v.detach().cpu().half().contiguous().clone() for k, v in model.state_dict().items()}, str(out / "speech.safetensors"))
    saved.unlink(missing_ok=True)  # only needed to pick up a run that stopped
    print(f"Done: {out / 'speech.safetensors'}. Next: python train/3_pack.py {out} --out my-models")


if __name__ == "__main__":
    main()

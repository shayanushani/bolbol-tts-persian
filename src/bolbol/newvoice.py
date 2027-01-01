"""Make a new voice for Bolbol (large) from one short clip.

    bolbol-voice clip.wav --out sara.safetensors --i-have-permission
    bolbol "salam, chetori?" --voice sara.safetensors
"""
import argparse
import sys
from pathlib import Path

# The two parts of Chatterbox that listen to a clip. Bolbol's own download leaves them out.
SOURCE, REVISION = "ResembleAI/chatterbox", "5bb1f6ee58e50c3b8d408bc82a6d3740c2db6e18"
SHORTEST = 5  # seconds


def make_voice(clip, out, folder=None):
    """Listens to a clip and writes a small voice file. The clip stays on this computer. Needs about 1 GB of downloads the first time."""
    import librosa
    import torch
    from chatterbox.models.s3gen import S3Gen
    from chatterbox.models.voice_encoder import VoiceEncoder
    from huggingface_hub import hf_hub_download
    from safetensors.torch import save_file

    clip, out = Path(clip), Path(out)
    if not clip.exists():
        raise FileNotFoundError(f"no clip at {clip}")
    if out.suffix != ".safetensors":
        raise ValueError("the voice file's name should end in .safetensors")
    if not out.resolve().parent.is_dir():
        raise FileNotFoundError(f"no folder at {out.parent}")
    sound = librosa.load(clip, sr=24000)[0]
    if len(sound) < SHORTEST * 24000:
        raise ValueError(f"the clip is {len(sound) / 24000:.1f} seconds long. Use one between {SHORTEST} and 15 seconds.")
    get = lambda name: torch.load(Path(folder) / name if folder else hf_hub_download(SOURCE, name, revision=REVISION), map_location="cpu", weights_only=True)
    listener, maker = VoiceEncoder(), S3Gen()
    listener.load_state_dict(get("ve.pt"))
    maker.load_state_dict(get("s3gen.pt"))
    listener.eval(), maker.eval()
    low = librosa.resample(sound, orig_sr=24000, target_sr=16000)
    with torch.inference_mode():
        heard = maker.embed_ref(sound[: 10 * 24000], 24000, device="cpu")
        rhythm = maker.tokenizer.forward([low[: 6 * 16000]], max_len=150)[0]
        speaker = torch.from_numpy(listener.embeds_from_wavs([low], sample_rate=16000)).mean(0, keepdim=True)
    parts = {"speaker": speaker, "rhythm": torch.atleast_2d(rhythm), "clip_tokens": heard["prompt_token"], "clip_sound": heard["prompt_feat"], "timbre": heard["embedding"]}
    save_file({f"voice.{k}": v.detach().cpu().clone().contiguous() for k, v in parts.items()}, str(out))
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(prog="bolbol-voice", description="Make a new Bolbol voice from one short clip (large only).")
    parser.add_argument("clip", help="5 to 15 seconds of one person talking, with no music or noise")
    parser.add_argument("--out", default="myvoice.safetensors", help="voice file to write (default: %(default)s)")
    parser.add_argument("--i-have-permission", action="store_true", help="required: it's your own voice, or the person said yes")
    args = parser.parse_args(argv)
    if not args.i_have_permission:
        print("Only copy a voice if it's yours or the person said yes. If so, add --i-have-permission", file=sys.stderr)
        return 1
    try:
        print(f'Saved {make_voice(args.clip, args.out)}. Try it: bolbol "salam, chetori?" --voice {args.out}')
    except (FileNotFoundError, ValueError) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

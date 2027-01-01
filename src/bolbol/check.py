"""Look for the hidden watermark in a sound file.

    bolbol-check clip.wav
"""
import argparse
import sys
from pathlib import Path


def has_watermark(clip):
    """True if Perth's watermark is in the clip. Bolbol (large) and other Chatterbox voices add it."""
    import librosa
    import perth

    if not Path(clip).exists():
        raise FileNotFoundError(f"no clip at {clip}")
    if perth.PerthImplicitWatermarker is None:  # perth hides a failed import
        raise RuntimeError('The watermark part is missing. Run: pip install "setuptools<81"')
    try:
        sound, rate = librosa.load(clip, sr=None)
    except Exception:
        raise RuntimeError(f"{clip} isn't a sound file I can open") from None
    return float(perth.PerthImplicitWatermarker().get_watermark(sound, sample_rate=rate)) > 0.5


def main(argv=None):
    parser = argparse.ArgumentParser(prog="bolbol-check", description="Look for the hidden watermark in a sound file.")
    parser.add_argument("clip", help="a sound file, such as bolbol.wav")
    try:
        found = has_watermark(parser.parse_args(argv).clip)
    except (FileNotFoundError, RuntimeError) as error:
        print(error, file=sys.stderr)
        return 1
    print("Watermark found: Very likely made by Bolbol or another Chatterbox voice." if found else "No watermark found.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

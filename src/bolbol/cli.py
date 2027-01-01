import argparse
import sys

from . import SIZES, VOICES, Voice


def main(argv=None):
    parser = argparse.ArgumentParser(prog="bolbol", description="Read Farsi or Finglish out loud.", formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    parser.add_argument("text", nargs="?", default="salam, chetori?", help="Farsi or Finglish, in quotes")
    parser.add_argument("--voice", default="anahita", help=f"who speaks: {', '.join(VOICES)}, or a voice file made with bolbol-voice")
    parser.add_argument("--size", choices=SIZES, default="large", help="which model")
    parser.add_argument("--out", default="bolbol.wav", help="sound file to write")
    args = parser.parse_args(argv)
    try:
        speech = Voice(args.size, args.voice).say(args.text)
    except (NotImplementedError, FileNotFoundError, ModuleNotFoundError, RuntimeError, ValueError) as error:
        print(error, file=sys.stderr)
        return 1
    print(f"Saved {speech.save(args.out)} ({speech.seconds:.1f} seconds, {args.voice}, {args.size})")
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Read a text file out loud, in Farsi or Finglish.

    python examples/read_file.py story.txt story.wav --voice rudaki
"""
import argparse
from pathlib import Path

from bolbol import Voice

parser = argparse.ArgumentParser(description="Read a text file out loud.")
parser.add_argument("text", help="a .txt file in Farsi or Finglish")
parser.add_argument("sound", help="the .wav file to write")
parser.add_argument("--voice", default="anahita")
args = parser.parse_args()

speech = Voice(voice=args.voice).say(Path(args.text).read_text(encoding="utf-8"))
print(f"Saved {speech.save(args.sound)} ({speech.seconds:.0f} seconds)")

"""A short conversation between Anahita and Rudaki.

    python examples/two_voices.py talk.wav
"""
import sys

import numpy as np

from bolbol import Speech, Voice

LINES = [
    ("anahita", "salam, chetori?"),
    ("rudaki", "khoobam, to chetori?"),
    ("anahita", "manam khoobam. berim ye chayi bekhorim?"),
    ("rudaki", "berim!"),
]

bolbol = Voice()
pause = np.zeros(8000, np.float32)  # a third of a second
parts = []
for name, line in LINES:
    bolbol.voice = name  # one model, both voices
    parts += [bolbol.say(line).samples, pause]
print("Saved", Speech(np.concatenate(parts)).save(sys.argv[1] if len(sys.argv) > 1 else "talk.wav"))

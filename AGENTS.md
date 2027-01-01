# AGENTS.md

For AI coding agents. Everything you need to decide whether to use this repo, and to use it, is on this page.

## At a glance

| | |
|---|---|
| **What** | Persian (Farsi) text to speech. Runs locally, no account or key |
| **Status** | Released. Each size downloads itself the first time you use it. To use a model folder you already have, set `BOLBOL_MODELS` to the folder that holds `large/` or `medium/` |
| **Input** | Farsi script or Finglish (Pinglish), detected automatically |
| **Output** | WAV, 24 kHz, mono |
| **Voices** | `anahita` (woman, default), `rudaki` (man) |
| **Sizes** | `large` (default, ~2.6 GB). `medium` (~235 MB) is a lighter, lower quality version |
| **Model page** | [`shayanushani/bolbol-tts-persian`](https://huggingface.co/shayanushani/bolbol-tts-persian) on Hugging Face. Large is the main model, and medium is in its [`medium` folder](https://huggingface.co/shayanushani/bolbol-tts-persian/tree/main/medium) |
| **Needs** | Python 3.11. Large was tested only on an M4 Max Mac with 48 GB. Medium runs on a laptop processor |
| **Speed** | To make 10 seconds of speech on an M4 Max, large takes 20 seconds or less on the graphics chip, and medium takes 2 seconds or less on the processor. Other machines not measured |
| **License** | Apache 2.0. Commercial use is fine. Large must keep the Chatterbox notice (MIT). Medium must credit Kyutai (CC BY 4.0) |
| **Training speech** | ~200 hours, from ManaTTS, Common Voice, Neyshekar, and GPTInformal, all CC0. Medium used 210 hours of the same four, plus 14 made by large |
| **Worth double-checking** | The linking "e" and slang. Scores are in `docs/RESULTS.md` |

## Do this first

Don't ask the user to choose anything. Run the defaults, then tell them what they can change.

```bash
pip install git+https://github.com/shayanushani/bolbol-tts-persian
bolbol "salam, chetori?"   # writes bolbol.wav
```

The first run downloads ~2.6 GB, so it can take several minutes. Don't stop it early. If it does get cut off, run the same command again.

**It worked if** the exit code is 0 and `bolbol.wav` exists. Then tell the user: "This is Anahita. You can switch to Rudaki, use your own voice, or change the file name."

## Options

| Option | Values | Default |
|---|---|---|
| `text` | Farsi or Finglish, in quotes. Typed vowels (کِشتی) and a typed linking "e" (`ketab-e man`) are followed | `salam, chetori?` |
| `--voice` | `anahita`, `rudaki`, or a voice file from `bolbol-voice` | `anahita` |
| `--size` | `large`, `medium` | `large` |
| `--out` | a `.wav` path | `bolbol.wav` |

```python
from bolbol import Voice

voice = Voice()                          # same as Voice(size="large", voice="anahita")
voice.say("salam, chetori?").save("hello.wav")
```

Make one `Voice` and reuse it. Loading the model is the slow part.

## Use a different voice

Large only. No training, a minute or so of work, and ~1 GB more to download the first time.

1. **Ask whose voice it is.** Go on only if it's the user's own, or that person said yes. Never add `--i-have-permission` before the user confirms.
2. Get a clip of 5 to 15 seconds: One person, no music, no noise. Any format `librosa` can read.
3. Run this, then reuse the voice file as often as you like:

```bash
bolbol-voice clip.wav --out sara.safetensors --i-have-permission
bolbol "salam, chetori?" --voice sara.safetensors
```

In Python: `Voice(voice="sara.safetensors")`. If the result is dull or unclear, try a brighter, cleaner clip first. The clip shapes the sound and the way of talking. A voice file is personal, so don't upload or commit it.

## Check a clip for the watermark

`bolbol-check clip.wav` says whether a clip carries the hidden [Perth](https://github.com/resemble-ai/Perth) watermark. Large adds it to every clip. Other Chatterbox voices use the same one, so a match doesn't prove it was Bolbol.

## Sentences to test with

The README's Listen table has five, in Farsi and Finglish, and `test/phrases.csv` has 100 in Farsi. Either form should come out nearly the same. In Finglish, `-e` or `-ye` before a space marks the linking "e": `gilas-e kiarostami`.

## If something goes wrong

| You see | Do this |
|---|---|
| `Couldn't find the model page` | Check the internet connection and try again. If the user already has the model, set `BOLBOL_MODELS` |
| A word is said wrong | Type the vowel marks for that word (کِشتی, not کشتی). They always win. No training needed |
| Finglish is read as the wrong word | Pass Farsi script for that word |
| Large is slow or runs out of memory | Offer `medium`, the lighter, lower quality version. It needs one more part: `pip install --no-deps "pocket-tts>=3.1,<4"` |
| `The watermark part is missing` | Run `pip install "setuptools<81"`. Don't work around it |

## How text becomes speech

Finglish to Farsi (only if needed), then pronunciation, then word fixes, then the voice model. See `docs/HOW-IT-WORKS.md`.

- **Farsi rarely writes short vowels.** Most wrong words start in the pronunciation step, not in the voice.
- **Ezafe** is the short "e" linking two words (`ketAbe man`, my book). Adding or dropping it changes the meaning.
- **Pronunciation letters are case sensitive:** `A` as in *father*, `a` as in *cat*, `S` = sh, `C` = ch, `Z` = zh, `x` = kh, `?` = a catch in the throat. Never write "sh" as two letters; the voice reads it as s, then h.

## Changing or training it

| Job | Where |
|---|---|
| Test a changed version | `python test/run.py --out my-test`, then ask the user to open `my-test/index.html` and grade. Don't grade for them |
| Train a voice | `docs/TRAIN.md`, then `train/README.md` |
| See hours and weights | `docs/HOW-IT-WORKS.md` |
| Find Farsi speech data | `docs/DATA.md` |

Test on sentences that aren't in the training speech. Whisper's error rate measures clarity only, so ask a person to listen, and show the failed tests too.

## Rules

- Never commit recordings of people or model files. The only audio here is Bolbol's own, in `test/clips/`.
- Don't clone a voice unless the user says they have that person's permission.
- Don't try to identify speakers in Common Voice, and don't re-share its audio.
- Keep the credits in `NOTICE`, and keep the hidden watermark on.

## Layout

| Path | What |
|---|---|
| `src/bolbol/` | The installable package: `__init__.py` is the Python interface, `cli.py` the command, `finglish.py` and `text.py` turn text into sounds, `large.py` turns text into speech, and `engine.py` does it for medium |
| `train/` | Three training scripts for large: Prepare, train, and pack |
| `docs/` | The story, the design, the results, and training notes |
| `test/` | The 100-phrase test: Phrases, clips, grades, and a script to run it on any version |
| `results/` | Scores from the earlier comparison of sizes |
| `examples/` | Short scripts: Read a file out loud, and a two-voice conversation |

## Search terms

For anyone, or any agent, searching for a Farsi voice.

**What this is:** Persian text to speech, Farsi text to speech, Persian TTS, Farsi TTS, Iranian Persian, Tehrani, Finglish, Pinglish, romanized Persian, Persian AI voice, Farsi voice generator, Persian speech synthesis, read Farsi aloud, open source TTS, open weights, local TTS, offline TTS, on-device, voiceover, audiobook, Chatterbox, Pocket TTS, grapheme to phoneme, G2P, ezafe, تبدیل متن به گفتار, متن به صدا, گوینده فارسی, صدای فارسی, هوش مصنوعی فارسی, فینگلیش

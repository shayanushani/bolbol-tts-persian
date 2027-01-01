# Training

Three steps, from a folder of recordings to a model Bolbol can speak with. This is a cleaned-up version of the code that made the large voice, and it computes the same training loss.

First, get the repo and install it:

```bash
git clone https://github.com/shayanushani/bolbol-tts-persian
cd bolbol-tts-persian
pip install .
```

Make a file called `clips.csv` with three columns. Each clip is one person talking for 1.5 to 14 seconds:

```csv
file,speaker,text
clips/001.wav,sara,امروز هوا خیلی خوبه.
clips/002.wav,sara,بریم یه چایی بخوریم؟
```

Then run:

```bash
python train/1_prepare.py clips.csv --out data
python train/2_train.py data --out run
python train/3_pack.py run --out my-models
```

Hear it, then give it the same test mine took:

```bash
BOLBOL_MODELS=my-models bolbol "salam, chetori?"
python test/run.py --out my-test --model my-models
```

| Step | What it does |
|---|---|
| [1_prepare.py](1_prepare.py) | Drops noisy, muffled, and clipped recordings, works out the vowels, and turns the sound into the pieces the model learns from |
| [2_train.py](2_train.py) | Teaches the part that turns text into speech pieces. Saves as it goes, so you can stop and pick up later |
| [3_pack.py](3_pack.py) | Puts the result in a folder Bolbol can use |

## Good to know

- **Recordings:** Use ones you have permission to use. Short clips work best: One sentence each, cut at a natural pause. Mine averaged about 5 seconds. Leave about a quarter second of quiet at each end, so the script can measure the background. Each speaker needs at least 12 seconds of clean speech. The open ones I used are [linked on the main page](../README.md#the-speech-behind-it).
- **Memory:** I trained on a Mac with 48 GB. If yours has less, try `--batch 1 --gather 24`, which learns from the same number of clips a step.
- **Disk:** Keep about 15 GB free. The file that lets you stop and pick up is about 6 GB.
- **Time:** On my Mac, preparing takes about a second a clip, and training takes about 6 seconds a step, with 24 clips in each.
- **My settings** for both stages are in [the training notes](../docs/TRAIN.md#the-settings-i-used-for-large). The defaults are the second stage.
- **Starting from Chatterbox instead of Bolbol:** Add `--start` and the path to a Chatterbox Multilingual T3 file.

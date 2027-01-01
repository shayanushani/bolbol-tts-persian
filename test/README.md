# The 100-phrase listening test

How natural does Bolbol sound? To find out, I had it say 100 Farsi phrases and graded every clip from 1 to 5. The phrases, the clips, and my grades are all here. If you change Bolbol, you can give your version the same test.

| What | Where |
|---|---|
| The 100 phrases, with my grade for each | [phrases.csv](phrases.csv) |
| The clips Bolbol made | [clips/](clips) |
| A page to hear the clips and grade them yourself | `index.html` (download the repo, then open it) |
| The script that gives your version the same test | [run.py](run.py) |

## What's in it

| Kind | Phrases | | Kind | Phrases |
|---|---|---|---|---|
| Everyday | 20 | | Formal | 10 |
| Questions | 10 | | Numbers | 8 |
| Slang | 10 | | Tricky words | 12 |
| Linking "e" | 10 | | Names | 10 |
| | | | Feeling | 10 |

Each voice reads 50. Bolbol got one try at each phrase, and I didn't pick the best takes.

## How I graded

One person graded (myself), so take it as directional, or grade the clips yourself. I asked one question: How natural does it sound?

| Score | Meaning |
|---|---|
| **5** | Excellent. Completely natural, could be a real person |
| **4** | Good. Mostly natural. You can tell it's a computer, but only just |
| **3** | Fair. Half and half. Clearly a computer, and a little distracting |
| **2** | Poor. Mostly unnatural and distracting, but bearable |
| **1** | Bad. Not natural at all, hard to listen to |

I could also mark any word that was said wrong. I marked none in all 100.

## How it did

| Voice | Clips graded | 5 | 4 | 3 | 2 | 1 | Average |
|---|---|---|---|---|---|---|---|
| **Anahita** | 50 | 5 | 44 | 1 | 0 | 0 | **4.08** |
| **Rudaki** | 50 | 1 | 47 | 2 | 0 | 0 | **3.98** |
| *Overall* | *100* | *6* | *91* | *3* | *0* | *0* | ***4.03*** |

## Test your own version

```bash
git clone https://github.com/shayanushani/bolbol-tts-persian
cd bolbol-tts-persian
pip install .
python test/run.py --out my-test
```

Then open `my-test/index.html` and grade. It shows your average next to Bolbol's, and nothing is sent anywhere.

| To test | Add |
|---|---|
| A model you changed | `--model my-models` (the folder that holds `large/`) |
| Your own voice | `--voice sara.safetensors` |
| Just a few phrases first | `--first 10` |

**Don't train on these phrases.** Then the test stays fair.

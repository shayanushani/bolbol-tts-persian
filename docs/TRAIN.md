# Train it or change it

The training code for large is in [`train/`](../train): Three steps, from a folder of recordings to a model you can speak with.

| I want to | Start here | Needs |
|---|---|---|
| Fix a word it says wrong | Type its vowel marks, as in کِشتی | Nothing, no training |
| Use another voice (large only) | `bolbol-voice`, with a 5 to 15 second clip | That person's permission, no training |
| Check if a change helped | [`test/`](../test), my 100-phrase listening test | Under 10 minutes to make the clips on an M4 Max, then your ears |
| Teach it more speech | [`train/`](../train) | A recent Mac with plenty of memory, or an NVIDIA card |

## What it took me

| Run | Time on one MacBook (M4 Max, 48 GB) |
|---|---|
| Large, first stage (ManaTTS, GPTInformal, and a little Common Voice) | 3.6 hours |
| Large, second stage (more Common Voice, and Neyshekar) | 10.6 hours |
| Medium, first night | 5.3 hours |
| Medium, longer run | about 11 hours |
| Small, copying medium | 5 hours |

## The settings I used for large

I only retrained the part of Chatterbox that turns text into speech pieces (about 536 million numbers). The part that turns those pieces into sound stayed as it was.

| | First stage | Second stage |
|---|---|---|
| Started from | Chatterbox Multilingual | The first stage |
| Steps, 24 clips each | 3,560 | 6,742 |
| Learning rate | 6e-5 | 5e-5 |
| Time | 3.6 hours | 10.6 hours |

When it speaks: Temperature 0.6, repetition penalty 1.6, and guidance 0.5.

## Run the medium version

```bash
pip install --no-deps "pocket-tts>=3.1,<4"   # the one extra part it needs
bolbol "salam, chetori?" --size medium
```

It downloads itself the first time (~235 MB), from [the medium folder](https://huggingface.co/shayanushani/bolbol-tts-persian/tree/main/medium) on Hugging Face.


## Ideas worth trying

They're all in one place: [Ideas to take it further](../README.md#ideas-to-take-it-further).

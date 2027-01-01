# Bolbol

**An open Persian (Farsi) text-to-speech model, trained on one laptop.** Type Farsi or Finglish (also called Pinglish, Farsi in English letters) and hear it in a natural voice.

**[Try it in your browser](https://huggingface.co/spaces/shayanushani/bolbol-tts-persian)**, with nothing to install.

- **Natural:** I graded 100 test clips myself, and 97% were Good or Excellent. [Every clip is here](test), so you can judge for yourself.
- **Types like people text:** Finglish works. It knows 1,000+ words and phrases that I personally curated, and 50,000+ more words from open Farsi text, and it sounds out anything new.
- **Private:** It runs on your own computer, even with the internet off.
- **Open:** Apache 2.0, with the method, the test, and the training notes all here.

## Listen

Two voices: **Anahita** (woman, the default) and **Rudaki** (man). They're blends of volunteers' voices and aren't meant to sound like any real person.

| Farsi | Finglish | English | Anahita | Rudaki |
|---|---|---|---|---|
| کوه‌های مازندران خیلی قشنگن. | koohhaye mazandaran kheyli ghashangan | The mountains of Mazandaran are so beautiful. | [▶ Play](https://huggingface.co/shayanushani/bolbol-tts-persian/blob/main/samples/anahita_1.wav) | [▶ Play](https://huggingface.co/shayanushani/bolbol-tts-persian/blob/main/samples/rudaki_1.wav) |
| من غذای هفت‌خوان شیراز رو خیلی دوست دارم. | man ghazaye haft khan-e shiraz ro kheyli doost daram | I really like Haft Khan's food in Shiraz. | [▶ Play](https://huggingface.co/shayanushani/bolbol-tts-persian/blob/main/samples/anahita_2.wav) | [▶ Play](https://huggingface.co/shayanushani/bolbol-tts-persian/blob/main/samples/rudaki_2.wav) |
| فیلم مورد علاقه‌م طعم گیلاس کیارستمیه. | filme morede alagham tame gilas-e kiarostamiye | My favorite film is 'Taste of Cherry' by Kiarostami. | [▶ Play](https://huggingface.co/shayanushani/bolbol-tts-persian/blob/main/samples/anahita_3.wav) | [▶ Play](https://huggingface.co/shayanushani/bolbol-tts-persian/blob/main/samples/rudaki_3.wav) |
| بوف کور صادق هدایت یه نمونه‌ی عالی از مدرنیسم ادبی اولیه‌ست. | boof-e koor-e sadegh hedayat ye nemooneye aali az modernisme adabiye avaliyast | Sadegh Hedayat's 'The Blind Owl' is a great example of early literary modernism. | [▶ Play](https://huggingface.co/shayanushani/bolbol-tts-persian/blob/main/samples/anahita_4.wav) | [▶ Play](https://huggingface.co/shayanushani/bolbol-tts-persian/blob/main/samples/rudaki_4.wav) |
| پیکان رو بذار دنده دوم، داریم می‌رسیم به این سربالایی. | peykan ro bezar dande dovom, darim miresim be in sarbalayi | Put the Peykan in second gear as we approach this uphill. | [▶ Play](https://huggingface.co/shayanushani/bolbol-tts-persian/blob/main/samples/anahita_5.wav) | [▶ Play](https://huggingface.co/shayanushani/bolbol-tts-persian/blob/main/samples/rudaki_5.wav) |

Paste any of these into the command below to try them. For 100 more clips, all first takes, see [the listening test](test).

## Quick start

```bash
pip install git+https://github.com/shayanushani/bolbol-tts-persian
bolbol "salam, chetori?"
```

You get `bolbol.wav`, in Anahita's voice. Add `--voice rudaki` to change who speaks, or `--out hello.wav` to change the file name. In Python:

```python
from bolbol import Voice

Voice().say("salam, chetori?").save("hello.wav")
```

| You need | Details |
|---|---|
| **Computer** | A recent Mac, or a computer with a graphics card. Tested on a MacBook Pro (M4 Max, 48 GB of memory) |
| **Python** | 3.11 |
| **Space** | ~2.6 GB for the voice, downloaded once, plus the software it runs on |
| **Speed** | ~20 seconds for 10 seconds of speech on that MacBook. Great for voiceovers and audio files |

## How I built it

**The question:** How good a Farsi voice can one person make with open recordings and just a laptop?

| Step | What I did |
|---|---|
| **1. Gathered** | ~200 hours of openly licensed Farsi speech from four sources |
| **2. Cleaned** | Dropped noisy and mismatched clips, kept the rest short (~5 seconds on average), and limited how much any one person counts |
| **3. Solved the vowels** | Farsi rarely writes them, so a pronunciation step works them out, and I correct its known mistakes |
| **4. Trained** | On top of Chatterbox, an open voice model by Resemble AI, for ~14 hours on one MacBook Pro |
| **5. Tested** | Round after round of blind listening, keeping only what won |

More: [How it works](docs/HOW-IT-WORKS.md), [the story](docs/JOURNEY.md), and [the training notes](docs/TRAIN.md).

## The 100-phrase listening test

100 new phrases, one take each, graded from 1 to 5 by one person (myself). Given the sample size, take it as directional, or [test it yourself](test).

| Voice | Clips graded | Excellent (5) | Good (4) | Fair (3) | Poor or Bad | Average |
|---|---|---|---|---|---|---|
| **Anahita** | 50 | 10% | 88% | 2% | 0% | **4.08** |
| **Rudaki** | 50 | 2% | 94% | 4% | 0% | **3.98** |
| *Overall* | *100* | *6%* | *91%* | *3%* | *0%* | ***4.03*** |

**Changed something? Give your version the same test.** [test/](test) has the phrases, the clips, my grades, and a script that runs it. See also [how the sizes compared and earlier rounds](docs/RESULTS.md).

## The speech behind it

Four open collections, **all CC0**, which means their owners share them for any use. Hours of different speech, after cleaning:

| Source | What it is | Hours |
|---|---|---|
| [ManaTTS](https://github.com/MahtaFetrat/ManaTTS-Persian-Speech-Dataset) | One reader | 88 |
| [Common Voice](https://commonvoice.mozilla.org/), by Mozilla | Many volunteers reading | 61 |
| [Neyshekar](https://github.com/amirivojdan/neyshekar) | Many volunteers reading | 48 |
| [GPTInformal](https://github.com/MahtaFetrat/GPTInformal-Persian-Speech-Dataset) | Casual speech | 6 |
| **Total** | | **203** |

Thank you to everyone who recorded, checked, and shared these. [How much each one counted](docs/HOW-IT-WORKS.md#they-didnt-count-equally).

**Building your own?** Here are [17 more sources of Farsi speech](docs/DATA.md), with hours and licenses.

## How small can it go?

I shrank it twice. **Medium is an 11 times smaller download than Large, and it makes 10 seconds of speech in ~2 seconds on my laptop, with no graphics chip.**

| Version | Download | Time to make 10 seconds of speech | Good or OK in a blind test |
|---|---|---|---|
| **[Bolbol (Large)](https://huggingface.co/shayanushani/bolbol-tts-persian)** | ~2.6 GB | ~20 seconds, on the graphics chip | 100% |
| **[Medium](https://huggingface.co/shayanushani/bolbol-tts-persian/tree/main/medium)** | ~235 MB | ~2 seconds | 89% |
| **Small** (an experiment) | ~80 MB | &lt;1 second | 59% |

**Where to get them:** Both Large and Medium are on Hugging Face. Large is the default, and the one you pick downloads by itself the first time.

**How I graded the sizes:** In a separate, earlier blind test, on a simpler three-point scale: Good, OK, or Bad. The last column counts Good and OK together. The 100-phrase test above uses five points. [Every score](docs/RESULTS.md#how-the-sizes-compared).

If you want something faster and smaller, and don't mind giving up some quality, add `--size medium` and hear for yourself. Its Rudaki is an earlier version of the voice. See [how I shrank it](docs/HOW-IT-WORKS.md#how-i-shrank-it) and [how to run it](docs/TRAIN.md#run-the-medium-version).

## Ideas to take it further

- **More casual speech, from podcasts.** Only ~6 of the 200 hours were casual, so this is the biggest opportunity, and **I think Farsi podcasts are a gold mine for it.** An RSS reader that finds popular podcasts and downloads the episodes would be a huge value add. Get the creators' permission first, and respect their copyright and terms of use.
- **More accents, plus Dari and Tajik.** Add voices from different regions, with each speaker's permission, and have people from those places judge them. Tajik is usually written in Cyrillic, so it would also need its own text step.
- **Smarter linking "e" (ezafe) and slang.** The next step for accuracy.
- **A dial for each speech source.** If you value one dataset over another, give it more weight, so the model learns more from it. A weight setting in the [training code](train) would make that easy to try. [Here's how I weighted mine](docs/HOW-IT-WORKS.md#they-didnt-count-equally).

## FAQ

Click a question to see its answer.

<details>
<summary><b>What do the words and names mean?</b></summary>

| Word | In plain words |
|---|---|
| **Farsi, or Persian** | The same language, like español and Spanish. Farsi is what its speakers call it (an endonym), and Persian is the English name for it (an exonym) |
| **Finglish, or Pinglish** | Farsi typed in English letters, like `salam` for سلام. It's common in texts and online, and handy if you speak Farsi but don't read or write it |
| **Short vowels** | The a, e, and o sounds that Farsi usually leaves out of its spelling. Readers know them from context, and Bolbol has to work them out |
| **Linking "e", or ezafe** | A small "e" sound that ties two words together, as in *ketab-e man* (my book). It's said out loud but rarely written |
| **Text to speech (TTS)** | Software that reads text out loud |
| **Model** | The file that holds what the computer learned. Here, it's how to speak Farsi |
| **Training** | Playing the computer many hours of speech with matching text, until it can speak new sentences on its own |
| **Large, medium, and small** | Three sizes of Bolbol. Bigger sounds better, and smaller is quicker |
| **Graphics chip** | The part of a computer that's best at this kind of math. Large is slow without one, and medium doesn't need it |
| **Blind test** | Grading clips without knowing which version made them |
| **Watermark** | A hidden signal in the sound that you can't hear but software can find |
| **Coding agent** | An AI helper that writes and runs code for you |
| **CC0 and Apache 2.0** | Licenses. CC0 lets anyone use something for any purpose. Apache 2.0 does too, if you keep the credits |
| **Bolbol** (بلبل) | The nightingale, the singing bird of Persian poetry. In the old poems, it sings to the rose |
| **Anahita** (آناهیتا) | The ancient Iranian goddess of water, healing, and wisdom. It's still a popular name for girls |
| **Rudaki** (رودکی) | A poet and musician from over 1,000 years ago, often called the father of Persian poetry |

</details>

<details>
<summary><b>It said the wrong word. Why?</b></summary>

Farsi usually leaves out short vowels, so one spelling can be two words. کشتی is both *keshti* (ship) and *koshti* (wrestling). If Bolbol picks the wrong one, add the small vowel mark, as in کِشتی for ship. In Finglish, a hyphen marks the linking "e", as in `ketab-e man`.

</details>

<details>
<summary><b>Is it private?</b></summary>

Completely. Once the model is downloaded, everything happens on your own computer, and nothing you type or make is sent anywhere. It even works with the internet off.

</details>

<details>
<summary><b>Can I use my own voice?</b></summary>

Yes, with no training. Record 5 to 15 seconds of one person talking, with no music or noise, and only with that person's permission:

```bash
bolbol-voice clip.wav --out sara.safetensors --i-have-permission
bolbol "salam, chetori?" --voice sara.safetensors
```

The clip stays on your computer. The first time downloads ~1 GB more.

</details>

<details>
<summary><b>Can I get a different take of the same line?</b></summary>

Yes. In Python, change the seed: `Voice().say("salam", seed=1)`.

</details>

<details>
<summary><b>Can my coding agent set it up?</b></summary>

Yes. Point it at this repo and say "make this read my text out loud". [AGENTS.md](AGENTS.md) has what it needs.

</details>

<details>
<summary><b>Can I use it in something I sell?</b></summary>

Yes. It's Apache 2.0. Keep the credits below.

</details>

<details>
<summary><b>Can people tell it's computer-made?</b></summary>

Yes, with software. Every clip from the full model carries a hidden watermark from [Perth](https://github.com/resemble-ai/Perth), an open tool by Resemble AI, the team behind Chatterbox. You can't hear it, but Perth can find it, even after the clip is turned into an MP3. Check any clip yourself:

```bash
bolbol-check bolbol.wav
```

Please leave it on. It helps people know what's real.

</details>

## Use good judgment and do no harm

- Don't copy anyone's voice without their permission.
- Respect licenses, privacy, and the people behind the recordings.
- Follow all laws and regulations.
- Don't use the speech to deceive, harass, or harm anyone.
- Always be ethical.

## If this helped you

Feel free to star [the GitHub repo](https://github.com/shayanushani/bolbol-tts-persian), like [the Hugging Face page](https://huggingface.co/shayanushani/bolbol-tts-persian), and share it. If you're feeling incredibly grateful, pass a good deed forward or donate to a charity of your choice.

## License and credits

**Bolbol's code and large model are [Apache 2.0](LICENSE).** Medium is built on Kyutai's open voice, so it also carries their CC BY 4.0 terms. If you share or build on it, please keep these credits ([full text](NOTICE)):

| Part | Built on | License |
|---|---|---|
| Voice | [Chatterbox](https://github.com/resemble-ai/chatterbox), by Resemble AI | MIT |
| Medium and small versions | [Pocket TTS](https://github.com/kyutai-labs/pocket-tts), by Kyutai | CC BY 4.0 |
| Pronunciation | [persian-g2p](https://huggingface.co/mehdi-hf/persian-g2p-0.6b), by Mehdi Allahyari ([GitHub](https://github.com/mallahyari)) | Apache 2.0 and MIT |
| Speech | The four collections above | CC0 |
| Finglish words | The four collections above, plus [HomoRich](https://huggingface.co/datasets/MahtaFetrat/HomoRich-G2P-Persian), by Mahta Fetrat and others | CC0 |

Also, a thank you to CoRal, the open Danish speech project. [Their Danish voice](https://huggingface.co/CoRal-project/roest-v3-chatterbox-500m), also built on Chatterbox, was a great example to learn from as I worked out how to train and share this one.

## How it works, in one picture

![Flowchart: Your text, turned into Farsi if it's Finglish, then pronunciation, then fixes, then the voice model, then speech](docs/how-it-works.png)

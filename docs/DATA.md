# Farsi speech data: What I used and what else is out there

Finding open Farsi speech took me a while, so here's my list. I hope it saves you some time.

## What I used

Four collections, all CC0. The hours are what was left after cleaning, for the large model. [How much each one counted](HOW-IT-WORKS.md#they-didnt-count-equally).

| Source | What it is | Hours used |
|---|---|---|
| [ManaTTS](https://github.com/MahtaFetrat/ManaTTS-Persian-Speech-Dataset) | One reader | 88 |
| [Common Voice](https://commonvoice.mozilla.org/) | Many volunteers reading | 61 |
| [Neyshekar](https://github.com/amirivojdan/neyshekar) | Many volunteers reading | 48 |
| [GPTInformal](https://github.com/MahtaFetrat/GPTInformal-Persian-Speech-Dataset) | Casual speech | 6 |

Common Voice and Neyshekar have about 360 more hours between them. I left those out because they were too noisy, or too much of one person.

## What I looked at but didn't use

From here on, the hours are before cleaning.

### Downloaded, but not in Bolbol

| Source | What it is | Hours | License | What to know |
|---|---|---|---|---|
| [YODAS](https://huggingface.co/datasets/espnet/yodas3.1) | YouTube speech | about 2,070 | CC BY 4.0 | No clear gain in a small test, and it's hard to tell which voices are computer-made |
| [PeerTube](https://tubedu.org) talks | Tech talks and tutorials | 27 | Public domain or CC BY, set per video | Needs cutting and matching to text |
| [FLEURS](https://huggingface.co/datasets/google/fleurs) | Many people reading | 14 | CC BY 4.0 | Doesn't say who is speaking |
| [Shabane](https://mehsen.ir) | A casual podcast | 8 | CC BY 4.0, except episode 1 | Needs cutting and matching to text |
| [FSI Persian course](https://archive.org/details/mike_worldmentoringacademy_03b) | Lessons from 1963 | 7 | Public domain (US government) | Old tape sound, with English mixed in |
| [HamBam](https://fd-repo.uni-bamberg.de/records/v80bg-h0243) | People telling stories | 3 | CC BY 4.0 | Casual speech |
| [Multi-CAST](https://zenodo.org/records/14859815) | 29 people retelling a short film | 1 | CC BY 4.0 | Casual speech |

**Why I dropped YouTube:** Permissions were also harder to be sure of. And training on computer-made voices by accident passes on another model's mistakes. Over many rounds that can wear a model down, which is called **model collapse**.

### Found, but not tried

| Source | What it is | Hours | License |
|---|---|---|---|
| [Persian and German corpus, University of Halle](https://sadar.uni-halle.de/handle/1914118/25) | 30 Persian speakers: Conversation, stories, voice messages, and reading | about 5 | CC BY 4.0 |
| [DLI Dari course](https://archive.org/details/Dari1a) | Dari lessons, in three parts | about 4 | Marked public domain |
| [Spoken Persian Wikipedia](https://commons.wikimedia.org/wiki/Category:Spoken_Persian_Wikipedia) | Articles read aloud | 3 | CC BY-SA 3.0 |
| [LibriVox](https://librivox.org/search?primary_key=21&search_category=language) | Classical poetry | about 2 | Public domain |
| [Lingua Libre](https://commons.wikimedia.org/wiki/Category:Lingua_Libre_pronunciation-fas) | About 4,200 single words | about 1 | CC0 or CC BY-SA 4.0, set per file |

### Ask first, or not for commercial use

| Source | What it is | Hours | What to know |
|---|---|---|---|
| [PersianVox](https://huggingface.co/datasets/saeedzou/persianvox) | YouTube speech, 3,248 speakers | about 2,400 | CC BY 4.0. You request access |
| [Masnavi reading](https://archive.org/details/masnairumiaudio) | One person reading Rumi | 85 | Marked public domain. I'd ask the reader first |
| [TehLUG talks](https://tehlug.org) | Tech talks with questions | about 50 | Mostly marked public domain. I'd ask the group and the speakers first |
| [DeepMine](https://arxiv.org/abs/1912.03627) | Many people reading | | On request |
| [Persian Speech Corpus](https://persianspeechcorpus.com) | One reader, in a studio | about 2.5 | CC BY-NC-SA 4.0, so not for commercial use |

## Where I'd look first

**Casual speech is the biggest gap.** Shabane, HamBam, Multi-CAST, the Halle corpus, and some PeerTube talks have people speaking naturally, not reading. For more ideas, see [Ideas to take it further](../README.md#ideas-to-take-it-further).

## Before you use any of it

- I checked these pages in December 2026. Licenses can change, so check again.
- No training recordings are in this repo. Get them from their own pages, and follow their terms.
- Common Voice asks you not to re-share its audio or try to identify its speakers.
- An open license covers the recording. Copying one person's voice still needs that person's permission.

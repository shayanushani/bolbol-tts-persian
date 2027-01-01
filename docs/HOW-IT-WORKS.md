# How it works

![Flowchart: Your text, turned into Farsi if it's Finglish, then pronunciation, then fixes, then the voice model, then speech](how-it-works.png)

## From text to speech

| Step | What it does | Example |
|---|---|---|
| **1. Finglish** (only if needed) | Turns English letters into Farsi. My hand-made bank goes first, then 50,000+ learned words, then it spells out what's left by sound | `salam` → سلام |
| **2. Pronunciation** | Fills in the vowels Farsi doesn't write, with [persian-g2p](https://huggingface.co/mehdi-hf/persian-g2p-0.6b). Medium uses the [tiny version](https://huggingface.co/mehdi-hf/persian-g2p-tiny), taught with the big one's answers | خونگی → `xunegi` |
| **3. Fixes** | Corrects words the tool is known to get wrong | `mishe` → `miSe` |
| **4. Voice** | Large reads Farsi with the vowels marked. Medium reads the sounds themselves | a sound file |

**Why step 1 is ordered this way:** A phrase in the word bank always wins. Inside a longer sentence, the sentence can overrule a single word.

**What about Finglish that isn't in the bank?** It still works. I switched the bank off and tried 504 phrases I had held back, and it got 92% of them right, letter for letter. The learned words come from HomoRich, Common Voice, ManaTTS, GPTInformal, and Neyshekar. It handles different spellings of the same word (khoobe, khube, xube), common endings, and accented letters like â and š. For a word it has never seen, such as a brand or a last name, it writes the most likely Farsi spelling from the sounds.

## How the voices were trained

```mermaid
flowchart LR
    subgraph Speech
        M["ManaTTS"]
        G["GPTInformal<br/>casual"]
        C["Common Voice"]
        N["Neyshekar"]
    end
    Speech --> L["Large<br/>on Chatterbox"]
    Speech --> S["Medium<br/>on Kyutai Pocket TTS"]
    L -- "speech in the two voices" --> S
```

Large learned from four open collections, on top of Chatterbox. Medium learned from the same four, plus practice speech that large made in the two voices, on top of Kyutai's Pocket TTS.

## How I shrank it

1. **Start from something small and good.** I took [Pocket TTS](https://github.com/kyutai-labs/pocket-tts), Kyutai's compact English voice, and gave it a new set of 38 letters and marks for Farsi sounds.
2. **Let the big model teach.** Bolbol made about 14 hours of clear practice speech as Anahita and Rudaki. I added 210 hours of the open recordings and trained overnight. That's medium.
3. **Shrink again.** Medium read about 100 hours of sentences, and a model with 15 times fewer numbers learned to copy it, step by step. That's small.
4. **Swap the pronunciation tool** for one about 70 times smaller, and teach it with the big one's answers.

## Training speech

Hours of different speech, after cleaning. I prepared each model's speech separately, so the hours differ a little:

| Source | Kind | Large | Medium, longer run |
|---|---|---|---|
| [ManaTTS](https://github.com/MahtaFetrat/ManaTTS-Persian-Speech-Dataset) | One reader | 88 | 100 |
| [Common Voice](https://commonvoice.mozilla.org/) | Many volunteers reading | 61 | 57 |
| [Neyshekar](https://github.com/amirivojdan/neyshekar) | Many volunteers reading | 48 | 47 |
| [GPTInformal](https://github.com/MahtaFetrat/GPTInformal-Persian-Speech-Dataset) | Casual | 6 | 6 |
| My two voices, made by the large model | Practice speech | 0 | 14 |
| **Total** | | **203** | **224** |

### They didn't count equally

| | Large | Medium, longer run |
|---|---|---|
| **Turned up** | Casual speech, played two to four times | My two voices, played twice |
| **Turned down** | ManaTTS, so one reader didn't drown out the rest: 80% of it in the first stage, and half in the second | Nothing |
| **Everything else** | Played once per pass | Played once per pass |

So a source with more hours had more say. **If you train your own, try other weights.** More casual speech is the first thing I'd turn up, but repeating it too often seemed to hurt: A second pass made the large voice worse at it.

### Sources I looked at but didn't use

There are 17 of them, with links, hours, and licenses, in [Farsi speech data](DATA.md).

No training recordings are in this repo. Get them from their own pages, and follow their terms. Common Voice asks you not to re-share its audio or try to identify its speakers.

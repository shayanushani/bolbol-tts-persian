# How it went

I wanted a good Farsi voice that anyone could use, check, and build on, and I wanted to learn how these things work by making one. This is what I tried and what I learned.

```mermaid
flowchart TD
    A["Open recordings"] --> B["Large voice<br/>about 14 hours of training"]
    B --> C["Second pass<br/>worse at casual Farsi, dropped"]
    B --> D["Practice speech<br/>in my two voices"]
    D --> E["First little voice, from zero<br/>the starting point"]
    D --> F["Medium voice on Kyutai's model<br/>one night: 5 Good, 5 OK, 0 Bad"]
    A --> F
    F --> G["Longer run<br/>sounds the same, clear and steady"]
    G --> H["Small voice, 15 times smaller<br/>an experiment"]
    B --> I["Blind comparison of sizes<br/>large sounds best of mine"]
    G --> I
    H --> I
    I --> J["New Anahita and Rudaki<br/>100 phrases, 4.03 out of 5"]
```

1. **I started with a big open model.** I taught Chatterbox better Farsi on about 200 hours of openly licensed speech.
2. **I dropped YouTube.** One version used it and one didn't. I heard no clear difference, so I kept the one where every source is openly licensed. YouTube also has more and more computer-made voices, and they're hard to spot. When AI learns from AI by accident, mistakes pile up, which is called model collapse. (Medium did learn partly from Bolbol's own speech, but on purpose, and mixed with about 15 times as much speech from real people.)
3. **Short clips beat long ones.** Early versions often ended a sentence with a knock, a thud, or a puff of breath. The cause was how I'd cut the recordings: Most clips ran about 13 seconds, and about 7 in 10 stopped mid-speech. So the model had hardly ever heard a short sentence, or one that ended. I cut them again at natural pauses, down to about 4 seconds each, dropped clips with stray noises, and tidied the ends. The noises became less common. Bolbol's final clips are short too, about 5 seconds on average.
4. **I made two voices that belong to nobody.** Each is a blend of several volunteers' voices. I compared them with 1,789 real readers. I kept adjusting both blends along the way, and by the end I had a clearer Anahita and a clearer Rudaki.
5. **I learned what a head start is worth.** My first little model started from zero, and a day of training wasn't enough to sound natural.
6. **So I built on something good.** Kyutai shares a compact, open English voice. After one night of Farsi on top of it, I rated 5 clips Good, 5 OK, and none Bad.
7. **More training wasn't always better.** A second pass over the same speech made the large voice worse at casual Farsi, so I dropped it.
8. **Words that look easy were some of the hardest.** Farsi leaves out most short vowels, so one spelling can be two words. کشتی is both *koshti* (wrestling) and *keshti* (ship). مرد is *mard* (man) or *mord* (died), گل is *gol* (flower) or *gel* (mud), and مهر can be *mehr* (kindness) or *mohr* (a stamp). Everyday sayings like *chert o pert* (nonsense) tripped it up too. I went back and forth on these for rounds, and ended up with a short list of fixes on top of the pronunciation tool.
9. **Smaller has a price.** I had the medium voice teach one with 15 times fewer numbers. It makes 10 seconds of speech in under a second, and a machine understands it almost as well, but medium sounds better, so that's the one I share.
10. **A blind test changed my plan.** I was going to lead with medium, because it's small and quick. Then I compared them on new phrases without knowing which was which, and large was clearly the better voice: 60% Good and none Bad, against 48% and 11%. So large is Bolbol, and medium is the lighter version.
11. **The voice clip matters as much as the training.** Rudaki didn't sound as clear as Anahita, so I made eight new versions, listened to them all, and picked the best one. No retraining was needed. On my 100-phrase test, his average went from 3.71 to 3.98 out of 5, and the two voices together reached 4.03.

## What I'd tell someone starting

- **Farsi hides its vowels.** They usually aren't written, so a voice has to guess. Many of the mistakes I could trace start there.
- **Machine scores can mislead.** Before I listened, the machine put medium well ahead of large. My ears said the opposite. Scores like that say whether words are clear, not whether a voice sounds good. Listen to everything.
- **Start from good open work,** and say so.

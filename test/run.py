"""Give any version of Bolbol the same listening test mine took, then grade it yourself.

    python test/run.py --out my-test                               the model you have now
    python test/run.py --out my-test --model my-models             a model you changed (the folder that holds large/)
    python test/run.py --out my-test --voice sara.safetensors      your own voice reads every sentence

Makes one clip a sentence, no second tries, then writes my-test/index.html. Open it and rate from 1 to 5.
Stopped halfway? Run it again, and it picks up where it left off.
"""
import argparse
import csv
import html
import json
import os
from pathlib import Path

HERE = Path(__file__).parent


def write_page(folder, rows, clip):
    """rows: dicts from phrases.csv. clip: turns a row into its sound file's name."""
    data = [{"id": r["id"], "fa": r["sentence"], "v": r["voice"].title(), "me": int(r["score"]) if r["score"] else None, "f": clip(r)} for r in rows]
    page = (HERE / "page.html").read_text(encoding="utf-8").replace("__COUNT__", str(len(data)))
    page = page.replace("__KEY__", html.escape(f"bolbol-test-{Path(folder).resolve()}").replace("\\", "/"))
    (Path(folder) / "index.html").write_text(page.replace("__CLIPS__", json.dumps(data, ensure_ascii=False)), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", default="my-test", help="folder for the clips and the grading page")
    parser.add_argument("--model", help="folder that holds large/ or medium/")
    parser.add_argument("--size", default="large", choices=("large", "medium"))
    parser.add_argument("--voice", help="one voice for every sentence (default: the voice each sentence had in my test)")
    parser.add_argument("--first", type=int, help="only the first few sentences, for a quick look")
    args = parser.parse_args()
    if args.model:
        os.environ["BOLBOL_MODELS"] = args.model
    from bolbol import Voice

    with open(HERE / "phrases.csv", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))[: args.first]
    clips = Path(args.out) / "clips"
    clips.mkdir(parents=True, exist_ok=True)
    voice = None
    for name in dict.fromkeys(args.voice or r["voice"] for r in rows):
        todo = [r for r in rows if (args.voice or r["voice"]) == name and not (clips / f"{r['id']}.wav").exists()]
        if not todo:
            continue
        if voice:
            voice.voice = name  # one model, both voices
        else:
            voice = Voice(args.size, name)
        for n, r in enumerate(todo, 1):
            speech = voice.say(r["sentence"], seed=int(r["seed"]))
            speech.save(clips / "unfinished.wav")
            (clips / "unfinished.wav").replace(clips / f"{r['id']}.wav")
            print(f"{Path(name).stem}: {n} of {len(todo)}", flush=True)
    write_page(args.out, [{**r, "voice": Path(args.voice).stem if args.voice else r["voice"]} for r in rows], lambda r: f"clips/{r['id']}.wav")
    print(f"Done. Open {Path(args.out) / 'index.html'} and rate the clips.")


if __name__ == "__main__":
    main()

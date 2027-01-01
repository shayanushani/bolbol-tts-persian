"""Step 3: Put your trained model where Bolbol can use it.

    python train/3_pack.py run --out my-models
    BOLBOL_MODELS=my-models bolbol "salam, chetori?"
    python test/run.py --out my-test --model my-models

Copies Bolbol's large folder and swaps in what you trained. Both voices, the watermark, and Finglish still work.
"""
import argparse
import shutil
from pathlib import Path

from bolbol import find_model
from safetensors.torch import load_file, save_file


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("run", help="the folder made by 2_train.py")
    parser.add_argument("--out", default="my-models", help="folder for the finished model (default: %(default)s)")
    args = parser.parse_args()

    source, target = find_model("large").resolve(), (Path(args.out) / "large").resolve()
    if target.exists():
        raise SystemExit(f"{target} is already there. Choose another --out.")
    trained = {"speech." + k: v for k, v in load_file(Path(args.run) / "speech.safetensors").items()}
    weights = load_file(source / "model.safetensors")
    if set(trained) != {k for k in weights if k.startswith("speech.")}:
        raise SystemExit("That file doesn't match this version of Bolbol.")
    shutil.copytree(source, target, ignore=lambda folder, names: {"model.safetensors", ".cache", "samples"} & set(names) if Path(folder) == source else set())
    save_file(weights | trained, str(target / "model.safetensors"))
    print(f'Saved {target}. Try it: BOLBOL_MODELS={args.out} bolbol "salam, chetori?"')


if __name__ == "__main__":
    main()

"""Kaggle's copy of the data (M2.md T27): model/mix.py's training sets and the two held-out sets, in one folder to
upload as a private Kaggle dataset for model/kaggle.ipynb.

    uv run model/mix.py out/train && uv run model/kaggle.py out/kaggle

Then upload OUT's two folders at kaggle.com/datasets (New Dataset, kept private), or with Kaggle's command line:
kaggle datasets init -p OUT, set its id, then kaggle datasets create -p OUT --dir-mode zip. The data holds Act text;
it goes to Kaggle, privately, by your choice of 13 Dec (decision 8).
"""
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVAL = {"uk-heldout.jsonl": ROOT / "out" / "examples" / "uk-heldout.jsonl",
        "indiaamend-200.jsonl": ROOT / "out" / "indiaamend-200" / "items.jsonl"}


def main(out):
    out = Path(out)
    shutil.copytree(ROOT / "out" / "train", out / "train", dirs_exist_ok=True)
    (out / "eval").mkdir(parents=True, exist_ok=True)
    for name, source in EVAL.items():
        shutil.copyfile(source, out / "eval" / name)
    size = sum(f.stat().st_size for f in out.rglob("*") if f.is_file())
    print(f"{out}: {len(list(out.rglob('*.jsonl')))} files, {size / 1e6:,.0f} MB")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])

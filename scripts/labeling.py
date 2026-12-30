"""Build the team's own labelled test set from real Egyptian SMS messages.

    python scripts/labeling.py make --count 300   # two identical blank sheets, one per person
    python scripts/labeling.py merge              # agreement score, then the final test set

Read docs/LABELING_GUIDE.md first.
"""

from __future__ import annotations

import argparse
import csv
import random
from pathlib import Path

from _path import ROOT
from datasets import load_zenodo, split

SHEETS = ROOT / "data" / "external" / "labeling"
FINAL = ROOT / "data" / "eval" / "team_test_set.csv"
LABELS = ("smishing", "promotional", "legitimate", "unsure")


def make(count: int, folder: Path = SHEETS) -> None:
    """Half spam and half ham, from the held-out half only, in random order.

    The sheet shows neither the original label nor this project's result, because either one
    would influence the person labelling.
    """
    if any((folder / f"annotator_{who}.csv").exists() for who in "AB"):
        raise SystemExit(f"Sheets already exist in {folder}. Move them away first, so no work is lost.")
    _, held_out = split(load_zenodo())
    rng = random.Random(42)
    spam = [s.text for s in held_out if s.positive]
    ham = [s.text for s in held_out if not s.positive and len(s.text) >= 25]
    chosen = rng.sample(spam, count // 2) + rng.sample(ham, count - count // 2)
    rng.shuffle(chosen)
    folder.mkdir(parents=True, exist_ok=True)
    for who in "AB":
        with (folder / f"annotator_{who}.csv").open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["id", "text", "label", "note"])
            writer.writerows([i, text, "", ""] for i, text in enumerate(chosen, 1))
    print(f"Wrote annotator_A.csv and annotator_B.csv to {folder}. Labels: {', '.join(LABELS)}")


def _read(path: Path) -> dict[str, dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        return {row["id"]: row for row in csv.DictReader(f)}


def merge(folder: Path = SHEETS, final: Path = FINAL) -> float:
    a, b = (_read(folder / f"annotator_{who}.csv") for who in "AB")
    wrong = [f"sheet {w}, row {i}: {r['label']!r}" for w, sheet in (("A", a), ("B", b)) for i, r in sheet.items() if r["label"].strip() not in LABELS]
    if wrong or a.keys() != b.keys():
        raise SystemExit("Finish both sheets first. Missing or unknown labels:\n" + "\n".join(wrong[:20]))
    first = [a[i]["label"].strip() for i in a]
    second = [b[i]["label"].strip() for i in a]
    kappa = cohen_kappa(first, second)
    print(f"Agreement: {sum(x == y for x, y in zip(first, second))}/{len(first)}, Cohen's kappa: {kappa:.2f}")

    decisions_path = folder / "disagreements.csv"
    decided = {i: r["final_label"].strip() for i, r in _read(decisions_path).items()} if decisions_path.exists() else {}
    open_cases = [i for i in a if a[i]["label"].strip() != b[i]["label"].strip() and decided.get(i) not in LABELS]
    if open_cases:
        with decisions_path.open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["id", "text", "label_A", "label_B", "final_label"])
            for i in a:
                if a[i]["label"].strip() != b[i]["label"].strip():
                    writer.writerow([i, a[i]["text"], a[i]["label"], b[i]["label"], decided.get(i, "")])
        print(f"{len(open_cases)} messages need a decision. Fill final_label in {decisions_path}, then run merge again.")
        return kappa

    rows = [(a[i]["text"], decided.get(i) or a[i]["label"].strip()) for i in a]
    with final.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["text", "sender", "label"])
        writer.writerows([text, "", label] for text, label in rows if label != "unsure")
    unsure = sum(label == "unsure" for _, label in rows)
    print(f"Wrote {len(rows) - unsure} messages to {final} ({unsure} unsure ones left out).")
    return kappa


def cohen_kappa(first: list[str], second: list[str]) -> float:
    """Agreement beyond chance: 1 is perfect, 0 is what guessing would give."""
    n = len(first)
    observed = sum(x == y for x, y in zip(first, second)) / n
    chance = sum(first.count(label) * second.count(label) for label in LABELS) / n**2
    return 1.0 if chance == 1 else (observed - chance) / (1 - chance)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("action", choices=["make", "merge"])
    parser.add_argument("--count", type=int, default=300)
    args = parser.parse_args()
    make(args.count) if args.action == "make" else merge()

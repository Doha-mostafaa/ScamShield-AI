"""Load evaluation data into one shape and split it without leaking near-copies.

    python scripts/datasets.py download       # fetches the UCI, Zenodo and SmishDetect files
    python scripts/datasets.py freeze NAME    # new dataset only: decide its dev/test split once

Data goes to data/external/, which is not committed. See docs/EVALUATION.md for sources,
licences and what each label really means.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import re
import sys
import urllib.request
import zipfile
from dataclasses import dataclass
from pathlib import Path

from _path import ROOT

from scamshield.normalize import fold
from scamshield.urls import find_urls

EXTERNAL = ROOT / "data" / "external"
SPLITS = ROOT / "data" / "eval" / "splits"
UCI_URL = "https://archive.ics.uci.edu/static/public/228/sms+spam+collection.zip"
SMISHDETECT_URL = "https://huggingface.co/datasets/shariul-islam/bengali-sms-smishing-dataset/resolve/main/data"
ZENODO_API = "https://zenodo.org/api/records/24934692"


@dataclass(frozen=True)
class Sample:
    text: str
    sender: str
    positive: bool
    label: str


@dataclass(frozen=True)
class Dataset:
    name: str
    positive_means: str
    samples: list[Sample]


def template_key(text: str) -> str:
    """Messages that differ only in numbers, links or punctuation share one key."""
    for raw, _, _ in find_urls(text):
        text = text.replace(raw, " link ")
    folded = re.sub(r"\d+", "0", fold(text).text)
    return " ".join(re.findall(r"\w+", folded))


def _fingerprint(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def freeze_split(dataset: Dataset) -> Path:
    """Decide the split once and save it.

    template_key() uses the project's own link finder, so without a saved file an improvement
    to that code would silently move messages between the halves. The file holds fingerprints
    only, no message text.
    """
    path = SPLITS / f"{dataset.name}.txt"
    if path.exists():
        raise FileExistsError(f"{path.name} already exists. Replacing it would spoil the held-out half.")
    kept, lines = set(), []
    for sample in dataset.samples:
        key = template_key(sample.text)
        if int(hashlib.sha256(key.encode()).hexdigest(), 16) % 2 == 0:
            continue  # development half: everything that is not listed
        lines.append(f"{'repeat' if key in kept else 'test'} {_fingerprint(sample.text)}")
        kept.add(key)
    SPLITS.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(dict.fromkeys(lines)) + "\n", encoding="utf-8")
    return path


def split(dataset: Dataset) -> tuple[list[Sample], list[Sample]]:
    """(development, test), about half each. Copies of a template always stay together.

    Repeats of a template inside the test half are left out, so one mass-sent message cannot
    dominate the score.
    """
    path = SPLITS / f"{dataset.name}.txt"
    if not path.exists():
        raise FileNotFoundError(f"No saved split. Run: python scripts/datasets.py freeze NAME")
    role = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        kind, fingerprint = line.split()
        role.setdefault(fingerprint, kind)
    development, test = [], []
    for sample in dataset.samples:
        fingerprint = _fingerprint(sample.text)
        kind = role.get(fingerprint)
        if kind is None:
            development.append(sample)
        elif kind == "test":
            test.append(sample)
            role[fingerprint] = "repeat"  # an identical copy later in the file is skipped
    return development, test


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def load_team(path: Path, name: str) -> Dataset:
    """CSV with columns text, sender, label (smishing, promotional or legitimate)."""
    rows = _read_csv(path)
    bad = {r["label"] for r in rows} - {"smishing", "promotional", "legitimate"}
    if bad:
        raise ValueError(f"{path.name}: unexpected labels {bad}")
    samples = [Sample(r["text"], r.get("sender", ""), r["label"] == "smishing", r["label"]) for r in rows]
    return Dataset(name, "smishing", samples)


def load_uci() -> Dataset:
    text = (EXTERNAL / "SMSSpamCollection").read_text(encoding="utf-8")
    pairs = (line.split("\t", 1) for line in text.splitlines() if "\t" in line)
    return Dataset(
        "uci_sms_spam", "spam of any kind, not smishing",
        [Sample(body, "", label == "spam", label) for label, body in pairs],
    )


def load_mendeley() -> Dataset:
    """Download by hand from https://data.mendeley.com/datasets/f45bkkt8pr/1 (the site
    blocks scripts) and put the CSV at data/external/Dataset_5971.csv."""
    rows = _read_csv(EXTERNAL / "Dataset_5971.csv")
    samples = []
    for row in rows:
        row = {k.strip().upper(): v for k, v in row.items() if k}
        label = row["LABEL"].strip().lower()
        if label != "spam":  # neither smishing nor legitimate, so it is left out
            samples.append(Sample(row["TEXT"], "", label == "smishing", label))
    return Dataset("mendeley_smishing", "smishing", samples)


def load_zenodo() -> Dataset:
    """Finds the text and label columns by content, because names vary between versions."""
    files = sorted((EXTERNAL / "zenodo").glob("*.csv"))
    if not files:
        raise FileNotFoundError("No CSV in data/external/zenodo")
    rows = _read_csv(max(files, key=lambda p: p.stat().st_size))
    columns = list(rows[0])
    labels = {"ham", "spam", "0", "1"}
    label_col = next(c for c in columns if {r[c].strip().lower() for r in rows[:2000]} <= labels)
    text_col = max(columns, key=lambda c: sum(len(r[c] or "") for r in rows[:500]))
    return Dataset(
        "zenodo_arabic_sms", "spam of any kind, not smishing",
        [Sample(r[text_col], "", r[label_col].strip().lower() in ("spam", "1"), r[label_col]) for r in rows if r[text_col].strip()],
    )


def load_smishdetect_english() -> Dataset:
    """English part of a labelled smishing set. 'normal' and 'promo' both count as legitimate."""
    import pandas

    files = sorted((EXTERNAL / "smishdetect").glob("*.parquet"))
    if not files:
        raise FileNotFoundError("Run: python scripts/datasets.py download")
    rows = pandas.concat([pandas.read_parquet(f) for f in files])
    rows = rows[rows["source"] == "English"]
    return Dataset(
        "smishdetect_english", "smishing",
        [Sample(r.text, "", r.label == "smish", r.label) for r in rows.itertuples()],
    )


LOADERS = {
    "dev": lambda: load_team(ROOT / "data/eval/dev_messages.csv", "dev_messages"),
    "team": lambda: load_team(ROOT / "data/eval/team_test_set.csv", "team_test_set"),
    "uci": load_uci,
    "mendeley": load_mendeley,
    "zenodo": load_zenodo,
    "smishdetect": load_smishdetect_english,
}


def _get(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "dataset-download/1.0"})
    with urllib.request.urlopen(request, timeout=120) as response:
        return response.read()


def download() -> None:
    EXTERNAL.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(io.BytesIO(_get(UCI_URL))) as archive:
        (EXTERNAL / "SMSSpamCollection").write_bytes(archive.read("SMSSpamCollection"))
    print("UCI SMS Spam Collection: done")
    folder = EXTERNAL / "smishdetect"
    folder.mkdir(exist_ok=True)
    for part in ("train", "validation", "test"):
        (folder / f"{part}.parquet").write_bytes(_get(f"{SMISHDETECT_URL}/{part}-00000-of-00001.parquet"))
    print("SmishDetect: done")
    folder = EXTERNAL / "zenodo"
    folder.mkdir(exist_ok=True)
    record = json.loads(_get(ZENODO_API))
    print("Zenodo licence:", record.get("metadata", {}).get("license"))
    for item in record["files"]:
        (folder / Path(item["key"]).name).write_bytes(_get(item["links"]["self"]))
        print("Zenodo file:", item["key"])


if __name__ == "__main__":
    if sys.argv[1:] == ["download"]:
        download()
    elif len(sys.argv) == 3 and sys.argv[1] == "freeze" and sys.argv[2] in LOADERS:
        print("Saved", freeze_split(LOADERS[sys.argv[2]]()))
    else:
        sys.exit(__doc__)

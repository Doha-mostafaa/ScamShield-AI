"""Does a trained classifier still work on messages from another source?

    python scripts/transfer_check.py

A model can score very well on held-out messages from its own dataset by learning that dataset's
style. This trains the simple baseline on one source and tests it on others. Development halves
only, so the held-out halves stay untouched.
"""

from __future__ import annotations

import json

from _path import ROOT
from datasets import LOADERS, split
from evaluate import metrics, trained_baseline


def main() -> None:
    smish, _ = split(LOADERS["smishdetect"]())
    uci, _ = split(LOADERS["uci"]())
    zenodo, _ = split(LOADERS["zenodo"]())
    own = LOADERS["dev"]().samples
    english = [s for s in own if not any("\u0600" <= c <= "\u06ff" for c in s.text)]
    arabic = [s for s in own if any("\u0600" <= c <= "\u06ff" for c in s.text)]
    results = []
    for trained_on, train, tested_on, test in (
        ("SmishDetect English (smishing)", smish, "our English and Franco development messages", english),
        ("SmishDetect English (smishing)", smish, "UCI real everyday messages (ham only)", [s for s in uci if not s.positive]),
        ("Zenodo Egypt (spam)", zenodo, "our Arabic development messages", arabic),
    ):
        predicted = trained_baseline(train, test)
        scores = metrics([s.positive for s in test], predicted)
        results.append({"trained_on": trained_on, "tested_on": tested_on, "messages": len(test), "positives": sum(s.positive for s in test), **scores})
        print(f"{trained_on} -> {tested_on}: {len(test)} messages, recall {scores['recall']}, false positive rate {scores['false_positive_rate']}")
    (ROOT / "results" / "transfer_check.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()

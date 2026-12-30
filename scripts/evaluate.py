"""Measure detection quality.

    python scripts/evaluate.py dev                 # the small development set, all of it
    python scripts/evaluate.py uci                 # development half: use this while tuning
    python scripts/evaluate.py uci --split test    # held-out half: run once, at the end
    python scripts/evaluate.py uci --show-errors   # list mistakes (development half only)

High and Medium count as "flagged". Unknown is NOT flagged, and is also reported on its own.
"""

from __future__ import annotations

import argparse
import json
import math
from collections import Counter
from datetime import date

from _path import ROOT
from datasets import LOADERS, Dataset, Sample, split

from scamshield.evidence import collect
from scamshield.normalize import fold
from scamshield.registry import load_registry
from scamshield.schemas import RiskLevel
from scamshield.verdict import decide

VARIANTS = {
    "Text rules only": {"use_text": True, "use_urls": False},
    "URL analysis only": {"use_text": False, "use_urls": True},
    "Full system": {"use_text": True, "use_urls": True},
}


def wilson(successes: int, total: int) -> list[float] | None:
    """95% confidence interval for a proportion. Reliable for small samples too."""
    if total == 0:
        return None
    z, p = 1.96, successes / total
    centre = (p + z * z / (2 * total)) / (1 + z * z / total)
    half = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / (1 + z * z / total)
    return [round(max(0.0, centre - half), 4), round(min(1.0, centre + half), 4)]


def metrics(truth: list[bool], flagged: list[bool]) -> dict:
    count = Counter(zip(truth, flagged))
    tp, fn, fp, tn = count[True, True], count[True, False], count[False, True], count[False, False]

    def ratio(a: int, b: int) -> float | None:
        return round(a / b, 4) if b else None

    precision, recall = ratio(tp, tp + fp), ratio(tp, tp + fn)
    return {
        "tp": tp, "fn": fn, "fp": fp, "tn": tn,
        "precision": precision,
        "recall": recall, "recall_ci95": wilson(tp, tp + fn),
        "f1": ratio(2 * tp, 2 * tp + fp + fn),
        "false_positive_rate": ratio(fp, fp + tn), "false_positive_rate_ci95": wilson(fp, fp + tn),
        "false_negative_rate": ratio(fn, tp + fn),
    }


def run_variant(samples: list[Sample], options: dict) -> list[tuple[RiskLevel, str]]:
    registry = load_registry()
    results = []
    for s in samples:
        verdict = decide(collect(s.text, registry, "en", s.sender, **options), "en")
        results.append((verdict.risk_level, verdict.rule_id))
    return results


def trained_baseline(train: list[Sample], test: list[Sample]) -> list[bool] | None:
    """TF-IDF + logistic regression: the simple trained model a project like this must be
    compared with. It learns from the development half and never sees the test half."""
    if min(sum(s.positive for s in train), sum(not s.positive for s in train)) < 20:
        return None
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline

    model = make_pipeline(
        TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), min_df=2, max_features=50_000),
        LogisticRegression(class_weight="balanced", max_iter=2000),
    )
    model.fit([s.text for s in train], [s.positive for s in train])
    return [bool(p) for p in model.predict([s.text for s in test])]


def evaluate(dataset: Dataset, which: str) -> tuple[dict, list[tuple[Sample, RiskLevel, str]]]:
    development, test = ([], []) if which == "all" else split(dataset)
    samples = {"all": dataset.samples, "dev": development, "test": test}[which]
    truth = [s.positive for s in samples]
    flagged_levels = (RiskLevel.HIGH, RiskLevel.MEDIUM)

    systems, full = {}, []
    for name, options in VARIANTS.items():
        full = run_variant(samples, options)
        systems[name] = metrics(truth, [level in flagged_levels for level, _ in full])
    if which == "test":
        predictions = trained_baseline(development, test)
        if predictions:
            systems["Trained baseline (TF-IDF + logistic regression)"] = metrics(truth, predictions)

    levels = Counter((s.label, level.value) for s, (level, _) in zip(samples, full))
    # The hardest legitimate messages are the ones that name a bank or wallet.
    registry = load_registry()
    named = [
        level in flagged_levels
        for s, (level, _) in zip(samples, full)
        if not s.positive and registry.find_mentions(fold(s.text).text)
    ]
    report = {
        "dataset": dataset.name,
        "positive_label_means": dataset.positive_means,
        "split": which,
        "date": date.today().isoformat(),
        "messages": len(samples),
        "positives": sum(truth),
        "unknown_rate": round(sum(level is RiskLevel.UNKNOWN for level, _ in full) / len(samples), 4),
        "levels_by_label": {
            label: {lv.value: levels[label, lv.value] for lv in RiskLevel} for label in sorted({s.label for s in samples})
        },
        "legitimate_naming_an_institution": {
            "messages": len(named), "flagged": sum(named), "flagged_rate_ci95": wilson(sum(named), len(named)),
        },
        "rules_fired": dict(Counter(rule for _, rule in full).most_common()),
        "systems": systems,
    }
    return report, [(s, level, rule) for s, (level, rule) in zip(samples, full)]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("dataset", choices=LOADERS)
    parser.add_argument("--split", choices=["all", "dev", "test"])
    parser.add_argument("--show-errors", type=int, nargs="?", const=40, default=0)
    args = parser.parse_args()
    which = args.split or ("all" if args.dataset in ("dev", "team") else "dev")
    if args.show_errors and which == "test":
        parser.error("Reading test-set mistakes and then changing the rules would spoil the test set.")

    report, rows = evaluate(LOADERS[args.dataset](), which)
    print(f"{report['dataset']} / {which}: {report['messages']} messages, {report['positives']} positive ({report['positive_label_means']})")
    print(f"{'':50}{'Prec':>7}{'Recall':>8}{'F1':>7}{'FPR':>8}")
    for name, m in report["systems"].items():
        cells = [m["precision"], m["recall"], m["f1"], m["false_positive_rate"]]
        print(f"{name:50}" + "".join(f"{'-' if c is None else format(c, '.3f'):>8}" for c in cells))
    print("Levels:", report["levels_by_label"], "\nUnknown rate:", report["unknown_rate"], "\nRules:", report["rules_fired"], "\nLegitimate messages that name an institution:", report["legitimate_naming_an_institution"])

    folder = ROOT / "results"
    folder.mkdir(exist_ok=True)
    (folder / f"{report['dataset']}__{which}.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    shown = 0
    for sample, level, rule in rows:
        if shown >= args.show_errors:
            break
        if sample.positive != (level in (RiskLevel.HIGH, RiskLevel.MEDIUM)):
            print(f"[{sample.label} -> {level.value} {rule}] {sample.text[:160]}")
            shown += 1


if __name__ == "__main__":
    main()

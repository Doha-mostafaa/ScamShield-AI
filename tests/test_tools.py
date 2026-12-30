import csv
import sys

import pytest

from conftest import ROOT
from scamshield.pipeline import Analyzer
from scamshield.report_html import render

sys.path.insert(0, str(ROOT / "scripts"))
import labeling  # noqa: E402


@pytest.mark.parametrize("language", ["en", "ar"])
def test_notebook_report_escapes_the_message(language):
    attack = "<img src=x onerror=alert(1)> Send your PIN http://a.com/<script>alert(1)</script>"
    page = render(Analyzer().analyze(attack, sender="<b>CIB</b>", language=language))
    assert "<script" not in page and "<img" not in page and "<b>CIB" not in page


def test_arabic_notebook_report_has_no_english_levels():
    page = render(Analyzer().analyze("ابعتلنا الكود اللي وصلك"))
    assert "مرتفع" in page and "High" not in page


def write(path, labels, column="label", extra=None):
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["id", "text", column])
        writer.writerows([i, f"message {i}", label] for i, label in enumerate(labels, 1))


def test_labeling_merge(tmp_path):
    a = ["smishing", "legitimate", "promotional", "unsure"]
    b = ["smishing", "legitimate", "smishing", "unsure"]
    write(tmp_path / "annotator_A.csv", a)
    write(tmp_path / "annotator_B.csv", b)
    final = tmp_path / "final.csv"
    labeling.merge(tmp_path, final)
    assert not final.exists()  # one disagreement is still open
    write(tmp_path / "disagreements.csv", ["", "", "promotional"], "final_label")
    labeling.merge(tmp_path, final)
    rows = list(csv.DictReader(final.open(encoding="utf-8")))
    assert [r["label"] for r in rows] == ["smishing", "legitimate", "promotional"]


def test_unfinished_sheets_are_refused(tmp_path):
    write(tmp_path / "annotator_A.csv", ["smishing", ""])
    write(tmp_path / "annotator_B.csv", ["smishing", "legitimate"])
    with pytest.raises(SystemExit):
        labeling.merge(tmp_path, tmp_path / "final.csv")


def test_kappa_matches_scikit_learn():
    metrics = pytest.importorskip("sklearn.metrics")
    first = ["smishing", "legitimate", "promotional", "legitimate", "smishing", "unsure"]
    second = ["smishing", "promotional", "promotional", "legitimate", "legitimate", "unsure"]
    assert labeling.cohen_kappa(first, second) == pytest.approx(metrics.cohen_kappa_score(first, second))


def test_demo_refuses_to_start_without_a_password(monkeypatch):
    import demo

    monkeypatch.setenv("NGROK_AUTHTOKEN", "x")
    monkeypatch.setenv("SCAMSHIELD_DEMO_PASSWORD", "short")
    with pytest.raises(SystemExit, match="at least 8"):
        demo.main()

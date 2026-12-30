import sys

import pytest

from conftest import ROOT

sys.path.insert(0, str(ROOT / "scripts"))
import datasets as data  # noqa: E402


def sample(text, positive=False):
    return data.Sample(text, "", positive, "x")


@pytest.fixture
def dataset(tmp_path, monkeypatch):
    monkeypatch.setattr(data, "SPLITS", tmp_path)
    texts = [f"offer {word} number {n} http://a.com/{n}" for word in ("red", "blue", "green", "black", "white", "pink") for n in range(3)]
    return data.Dataset("toy", "spam", [sample(t) for t in texts + texts[:2]])


def test_copies_of_a_template_never_cross_the_split(dataset):
    data.freeze_split(dataset)
    development, test = data.split(dataset)
    assert development and test
    keys = [data.template_key(s.text) for s in test]
    assert len(keys) == len(set(keys))
    assert not set(keys) & {data.template_key(s.text) for s in development}


def test_split_does_not_move_when_the_link_finder_changes(dataset, monkeypatch):
    data.freeze_split(dataset)
    before = data.split(dataset)
    monkeypatch.setattr(data, "find_urls", lambda text: [])
    assert data.split(dataset) == before


def test_a_saved_split_is_never_replaced(dataset):
    data.freeze_split(dataset)
    with pytest.raises(FileExistsError):
        data.freeze_split(dataset)


def test_baseline_trains_on_one_half_and_predicts_the_other():
    pytest.importorskip("sklearn")
    from evaluate import trained_baseline

    train = [sample(f"win a prize now {n}", True) for n in range(25)] + [sample(f"see you at lunch {n}") for n in range(25)]
    assert trained_baseline(train, [sample("win a prize"), sample("see you at lunch")]) == [True, False]

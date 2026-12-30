import pytest

from scamshield.catalogue import CATALOGUE
from scamshield.pipeline import Analyzer
from scamshield.rag import QUERIES, build_index, load_documents, make_chunks


def test_every_note_names_its_source():
    documents = load_documents()
    assert documents
    for doc in documents:
        assert doc["title"] and doc["source_name"] and doc["source_url"].startswith("https://"), doc["doc_id"]


def test_queries_match_real_evidence_codes():
    assert set(QUERIES) <= set(CATALOGUE)


def test_an_unrelated_folder_is_never_deleted(tmp_path):
    pytest.importorskip("langchain_chroma")
    (tmp_path / "thesis.docx").write_text("important")
    with pytest.raises(FileExistsError):
        build_index(tmp_path)
    assert (tmp_path / "thesis.docx").exists()


def test_index_round_trip(tmp_path):
    """Uses fake embeddings: it tests storage and metadata, not retrieval quality."""
    pytest.importorskip("langchain_chroma")
    from langchain_core.embeddings import DeterministicFakeEmbedding

    from scamshield.rag import Retriever

    fake = DeterministicFakeEmbedding(size=32)
    index = tmp_path / "index"
    assert build_index(index, fake) == len(make_chunks(load_documents()))
    retriever = Retriever(index, fake)
    report = Analyzer(retriever=retriever).analyze("CIB: Your card is blocked. Verify at http://cib-eg.support/login")
    assert 0 < len(report.guidelines) <= 4
    assert len({g.text for g in report.guidelines}) == len(report.guidelines)


def test_the_sms_text_is_never_a_search_query():
    class Spy:
        def __init__(self):
            self.evidence = None

        def for_evidence(self, evidence):
            self.evidence = evidence
            return []

    spy = Spy()
    Analyzer(retriever=spy).analyze("Send your PIN. zebra-marker")
    assert all("zebra-marker" not in QUERIES.get(e.code, "") for e in spy.evidence)


def test_report_survives_a_broken_index():
    class Broken:
        def for_evidence(self, evidence):
            raise RuntimeError("index is damaged")

    report = Analyzer(retriever=Broken()).analyze("Send your PIN")
    assert report.verdict.risk_level.value == "High" and "RETRIEVAL_FAILED" in report.notes

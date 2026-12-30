"""Build the guideline index used by RAG.

    python scripts/build_index.py          # build
    python scripts/build_index.py --test   # build, then measure retrieval quality
"""

from __future__ import annotations

import json
import sys

from _path import ROOT

from scamshield import config
from scamshield.rag import Retriever, build_index


def test_retrieval(k: int = 3) -> None:
    """hit@k: share of questions with a relevant document in the first k results.
    MRR: average of 1/position of the first relevant document."""
    cases = json.loads((ROOT / "data/eval/retrieval_queries.json").read_text(encoding="utf-8"))
    retriever = Retriever()
    hits, reciprocal = 0, 0.0
    for case in cases:
        found = [g.doc_id for g in retriever.search(case["query"], k=k)]
        position = next((i for i, doc in enumerate(found, 1) if doc in case["relevant"]), None)
        if position:
            hits += 1
            reciprocal += 1 / position
        else:
            print(f"  MISS  {case['query']}  ->  {found}")
    print(f"hit@{k}: {hits}/{len(cases)} = {hits / len(cases):.2f}   MRR@{k}: {reciprocal / len(cases):.2f}")


if __name__ == "__main__":
    print(f"Indexed {build_index()} passages with {config.EMBEDDING_MODEL} in {config.INDEX_DIR}")
    if "--test" in sys.argv:
        test_retrieval()

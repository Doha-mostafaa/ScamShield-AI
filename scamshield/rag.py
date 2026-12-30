"""Stage 6: retrieve security guidance that helps explain the evidence.

RAG never decides whether a domain is official or whether a link is malicious.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from . import config
from .schemas import Evidence, Guideline

COLLECTION = "security_guidelines"

# One search query per kind of finding. The SMS itself is never used as the query: it was
# written by an unknown person and could steer what is retrieved.
QUERIES = {
    "CREDENTIAL_SHARE_REQUEST": "bank will never ask you to share OTP, PIN, password or card details",
    "CREDENTIAL_ENTRY_REQUEST": "bank will never ask you to share OTP, PIN, password or card details",
    "CODE_DELIVERY": "what a one-time verification code is and why nobody should ask you for it",
    "ACCOUNT_THREAT": "messages that threaten serious consequences if you do not respond immediately",
    "URGENCY": "urgent language is a sign of phishing",
    "VERIFICATION_REQUEST": "message asks customer to update or verify bank data",
    "MONEY_REQUEST": "someone asks you to transfer money or pay a fee",
    "PRIZE": "fake prize and lottery scams ask you to pay to collect",
    "UNREALISTIC_OFFER": "fake prize and lottery scams ask you to pay to collect",
    "NEW_NUMBER_CLAIM": "someone asks you to transfer money or pay a fee",
    "CALLBACK_REQUEST": "do not call the number in the message, contact the company with a number you know is real",
    "SENDER_PERSONAL_NUMBER": "scammers pretend to be your bank and contact you",
    "BRAND_DOMAIN_MISMATCH": "fake websites that imitate a bank",
    "URL_SHORTENER": "shortened links hide the real destination",
    "URL_NOT_IN_REGISTRY": "do not click links in unexpected text messages",
    "OFFICIAL_DOMAIN_EMBEDDED": "check the web address carefully for misspellings or a wrong domain ending",
    "SAME_NAME_OTHER_ENDING": "check the web address carefully for misspellings or a wrong domain ending",
    "LOOKALIKE_CHARACTERS": "check the web address carefully for misspellings or a wrong domain ending",
    "BRAND_NAME_IN_DOMAIN": "check the web address carefully for misspellings or a wrong domain ending",
    "SIMILAR_SPELLING": "check the web address carefully for misspellings or a wrong domain ending",
    "URL_OFFICIAL": "https and the padlock do not prove a website is legitimate",
}


def load_documents(folder: Path = config.KNOWLEDGE_DIR) -> list[dict]:
    """Read the notes. Each file starts with a JSON header, then '## ' sections."""
    documents = []
    for path in sorted(folder.glob("*.md")):
        header, _, body = path.read_text(encoding="utf-8").partition("\n---\n")
        documents.append({"doc_id": path.stem, **json.loads(header), "body": body.strip()})
    return documents


def make_chunks(documents: list[dict], size: int = 700, overlap: int = 80) -> list[tuple[str, dict]]:
    """One chunk per section. Only sections longer than `size` characters are split further."""
    from langchain_text_splitters import RecursiveCharacterTextSplitter

    splitter = RecursiveCharacterTextSplitter(chunk_size=size, chunk_overlap=overlap)
    chunks = []
    for doc in documents:
        metadata = {k: doc[k] for k in ("doc_id", "title", "source_name", "source_url", "language")}
        for section in doc["body"].split("## "):
            if section.strip():
                heading, _, text = section.strip().partition("\n")
                for piece in splitter.split_text(text.strip()):
                    chunks.append((f"{heading}\n{piece}", metadata))
    return chunks


def _embeddings():
    from langchain_huggingface import HuggingFaceEmbeddings

    # The e5 models were trained with these prefixes and work worse without them.
    return HuggingFaceEmbeddings(
        model_name=config.EMBEDDING_MODEL,
        encode_kwargs={"prompt": "passage: ", "normalize_embeddings": True},
        query_encode_kwargs={"prompt": "query: ", "normalize_embeddings": True},
    )


def build_index(index_dir: Path = config.INDEX_DIR, embeddings=None) -> int:
    from langchain_chroma import Chroma

    chunks = make_chunks(load_documents())
    if index_dir.exists():
        # The folder can be set by the user, so never delete one that is not an index.
        if any(index_dir.iterdir()) and not (index_dir / "chroma.sqlite3").exists():
            raise FileExistsError(f"{index_dir} is not an index folder. Choose an empty folder.")
        shutil.rmtree(index_dir)
    index_dir.mkdir(parents=True)
    Chroma.from_texts(
        texts=[text for text, _ in chunks],
        metadatas=[metadata for _, metadata in chunks],
        embedding=embeddings or _embeddings(),
        collection_name=COLLECTION,
        persist_directory=str(index_dir),
        collection_metadata={"hnsw:space": "cosine"},
    )
    return len(chunks)


class Retriever:
    def __init__(self, index_dir: Path = config.INDEX_DIR, embeddings=None):
        from langchain_chroma import Chroma

        if not index_dir.exists():
            raise FileNotFoundError(f"No index in {index_dir}. Run: python scripts/build_index.py")
        self._store = Chroma(
            collection_name=COLLECTION,
            embedding_function=embeddings or _embeddings(),
            persist_directory=str(index_dir),
        )

    def search(self, query: str, k: int = 3) -> list[Guideline]:
        return [
            Guideline(text=doc.page_content, **{f: doc.metadata[f] for f in ("doc_id", "title", "source_name", "source_url")})
            for doc in self._store.similarity_search(query, k=k)
        ]

    def for_evidence(self, evidence: list[Evidence], limit: int = 4) -> list[Guideline]:
        """Best passage for each different question, then second-best ones, without repeats."""
        queries = list(dict.fromkeys(QUERIES[e.code] for e in evidence if e.code in QUERIES))[:6]
        ranked = [self.search(q, k=2) for q in queries]
        picked: dict[str, Guideline] = {}
        for position in range(2):
            for results in ranked:
                if position < len(results) and len(picked) < limit:
                    picked.setdefault(results[position].text, results[position])
        return list(picked.values())

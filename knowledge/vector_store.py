"""ChromaDB vector store for scientific evidence chunks."""

from __future__ import annotations

import uuid

from config import CHROMA_DIR, TOP_EVIDENCE_CHUNKS


class EvidenceVectorStore:
    def __init__(self, collection_name: str = "scientific_evidence"):
        try:
            import chromadb
            from chromadb.utils import embedding_functions
        except ImportError as exc:
            raise ImportError(
                "chromadb is required for PDF intelligence. "
                "Install with: pip install chromadb"
            ) from exc

        self.client = chromadb.PersistentClient(path=str(CHROMA_DIR))
        ef = embedding_functions.DefaultEmbeddingFunction()
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            embedding_function=ef,
            metadata={"hnsw:space": "cosine"},
        )

    def ingest_chunks(self, chunks: list[dict], session_id: str) -> int:
        if not chunks:
            return 0
        ids = []
        documents = []
        metadatas = []
        for chunk in chunks:
            chunk_id = f"{session_id}_{chunk['id']}_{uuid.uuid4().hex[:8]}"
            ids.append(chunk_id)
            documents.append(chunk["content"])
            meta = dict(chunk.get("metadata") or {})
            meta["session_id"] = session_id
            meta["section"] = chunk.get("section", "")
            metadatas.append(meta)
        self.collection.add(ids=ids, documents=documents, metadatas=metadatas)
        return len(ids)

    def query(self, query_text: str, session_id: str, n_results: int = TOP_EVIDENCE_CHUNKS) -> list[dict]:
        if not query_text.strip():
            return []
        try:
            results = self.collection.query(
                query_texts=[query_text],
                n_results=n_results,
                where={"session_id": session_id},
            )
        except Exception:
            return []

        chunks: list[dict] = []
        docs = results.get("documents") or [[]]
        metas = results.get("metadatas") or [[]]
        dists = results.get("distances") or [[]]
        for doc, meta, dist in zip(docs[0], metas[0], dists[0]):
            chunks.append(
                {
                    "content": doc,
                    "metadata": meta,
                    "distance": dist,
                    "section": meta.get("section"),
                    "title": meta.get("title"),
                    "doi": meta.get("doi"),
                    "year": meta.get("year"),
                }
            )
        return chunks

    def clear_session(self, session_id: str) -> None:
        try:
            self.collection.delete(where={"session_id": session_id})
        except Exception:
            pass


def fallback_rank_chunks(chunks: list[dict], query: str, limit: int = TOP_EVIDENCE_CHUNKS) -> list[dict]:
    """Simple keyword ranking when ChromaDB is unavailable."""
    terms = [t.lower() for t in query.split() if len(t) > 3]
    section_weight = {"methods": 3, "results": 3, "limitations": 2, "discussion": 2}

    def score(chunk: dict) -> int:
        text = chunk.get("content", "").lower()
        section = (chunk.get("section") or chunk.get("metadata", {}).get("section") or "")
        s = section_weight.get(section, 1)
        s += sum(2 for term in terms if term in text)
        return s

    ranked = sorted(chunks, key=score, reverse=True)
    return ranked[:limit]

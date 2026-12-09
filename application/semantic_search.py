"""Search indexed catalogue exhibits by cosine similarity."""

import json
import sys

import faiss
import numpy as np

from build_index import INDEX_PATH, METADATA_PATH
from embedding_client import embed_text


def semantic_search(query: str, top_k: int = 5) -> list[dict]:
    """Return top matching exhibit metadata with cosine similarity scores."""
    index = faiss.read_index(str(INDEX_PATH))
    metadata = json.loads(METADATA_PATH.read_text(encoding="utf-8"))
    if index.ntotal != len(metadata):
        raise ValueError("FAISS index and metadata have different exhibit counts")
    vector = np.asarray([embed_text(query)], dtype="float32")
    if vector.shape[1] != index.d:
        raise ValueError("Query embedding dimension does not match the FAISS index")
    faiss.normalize_L2(vector)
    scores, positions = index.search(vector, min(top_k, index.ntotal))
    return [{**metadata[int(position)], "similarity_score": float(score)}
            for score, position in zip(scores[0], positions[0]) if position >= 0]


if __name__ == "__main__":
    query = " ".join(sys.argv[1:]) or "Indian bronze sculpture"
    print(f"Search query: {query}")
    for rank, item in enumerate(semantic_search(query), 1):
        print(f"{rank}. {item['exhibit_id']} — {item['name']} ({item['gallery']}) | similarity: {item['similarity_score']:.4f}")

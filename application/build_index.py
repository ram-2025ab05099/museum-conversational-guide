"""Build a cosine-similarity FAISS index from the generated catalogue PDF."""

import json
import re
from pathlib import Path

import faiss
import numpy as np
from pypdf import PdfReader

from embedding_client import embed_texts


DATASETS = Path(__file__).resolve().parent / "datasets"
PDF_PATH = DATASETS / "pdf" / "museum_exhibit_catalogue.pdf"
EXHIBITS_PATH = DATASETS / "exhibits.json"
INDEX_PATH = DATASETS / "exhibits.faiss"
METADATA_PATH = DATASETS / "index_metadata.json"
ID_LINE = re.compile(r"(?m)^MET-\d+\b")


def extract_chunks() -> dict[str, str]:
    """Return one PDF text chunk for each exhibit ID."""
    text = "\n".join(page.extract_text() or "" for page in PdfReader(str(PDF_PATH)).pages)
    matches = list(ID_LINE.finditer(text))
    chunks = {}
    for position, match in enumerate(matches):
        exhibit_id = match.group()
        if exhibit_id in chunks:
            raise ValueError(f"Duplicate exhibit ID in PDF: {exhibit_id}")
        end = matches[position + 1].start() if position + 1 < len(matches) else len(text)
        chunks[exhibit_id] = text[match.start():end].strip()
    return chunks


def main() -> None:
    exhibits = json.loads(EXHIBITS_PATH.read_text(encoding="utf-8"))
    chunks = extract_chunks()
    ids = [item["exhibit_id"] for item in exhibits]
    if len(ids) != len(set(ids)) or set(ids) != set(chunks):
        raise ValueError("Exhibit IDs in JSON and PDF must match exactly")

    metadata = [{**item, "text": chunks[item["exhibit_id"]]} for item in exhibits]
    vectors = []
    for start in range(0, len(metadata), 10):
        vectors.extend(embed_texts([item["text"] for item in metadata[start:start + 10]]))
    matrix = np.asarray(vectors, dtype="float32")
    if matrix.ndim != 2 or matrix.shape[0] != len(metadata):
        raise ValueError("Embedding endpoint returned an unexpected number of vectors")
    faiss.normalize_L2(matrix)
    index = faiss.IndexFlatIP(matrix.shape[1])
    index.add(matrix)
    faiss.write_index(index, str(INDEX_PATH))
    METADATA_PATH.write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Indexed {index.ntotal} exhibits ({index.d} dimensions)")
    print(f"FAISS index: {INDEX_PATH}")
    print(f"Metadata: {METADATA_PATH}")


if __name__ == "__main__":
    main()

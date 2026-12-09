"""Minimal embedding client for an OpenAI-compatible endpoint."""

import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from openai import DefaultHttpxClient, OpenAI


load_dotenv(Path(__file__).with_name(".env"))


def embed_texts(texts: list[str]) -> list[list[float]]:
    """Return one embedding per input text, in input order."""
    if not texts:
        return []
    client = OpenAI(
        base_url=os.environ["EMBEDDING_BASE_URL"],
        api_key=os.getenv("EMBEDDING_API_KEY") or "not-required",
        http_client=DefaultHttpxClient(
            verify=os.getenv("EMBEDDING_SSL_VERIFY", "true").strip().lower() not in {"false", "0", "no", "off"}
        ),
    )
    response = client.embeddings.create(model=os.environ["EMBEDDING_MODEL"], input=texts)
    return [item.embedding for item in sorted(response.data, key=lambda item: item.index)]


def embed_text(text: str) -> list[float]:
    """Return the embedding for one text."""
    return embed_texts([text])[0]


if __name__ == "__main__":
    texts = sys.argv[1:] or ["A bronze sculpture from India.", "A woven textile from India."]
    vectors = embed_texts(texts)
    for text, vector in zip(texts, vectors):
        print(f"{text!r}: {len(vector)} dimensions")

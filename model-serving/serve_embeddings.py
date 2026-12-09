"""Serve local BGE-M3 through a minimal OpenAI-compatible embeddings endpoint."""

import argparse
from pathlib import Path


MODEL_ID = "BAAI/bge-m3"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-dir", type=Path, default=Path(__file__).resolve().parent / "models" / "bge-m3")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8001)
    parser.add_argument("--device", choices=["auto", "cpu", "cuda"], default="auto")
    args = parser.parse_args()

    import torch
    import uvicorn
    from fastapi import FastAPI, HTTPException
    from sentence_transformers import SentenceTransformer

    device = ("cuda" if torch.cuda.is_available() else "cpu") if args.device == "auto" else args.device
    if device == "cuda" and not torch.cuda.is_available():
        parser.error("CUDA was requested but is unavailable")
    model = SentenceTransformer(str(args.model_dir), device=device, local_files_only=True)
    app = FastAPI()

    @app.post("/v1/embeddings")
    def embeddings(request: dict):
        if request.get("model") != MODEL_ID:
            raise HTTPException(400, f"Model must be {MODEL_ID}")
        texts = request.get("input")
        if isinstance(texts, str):
            texts = [texts]
        if not isinstance(texts, list) or not texts or not all(isinstance(text, str) for text in texts):
            raise HTTPException(400, "input must be a non-empty string or list of strings")
        vectors = model.encode(texts, convert_to_numpy=True)
        return {"object": "list", "model": MODEL_ID,
                "data": [{"object": "embedding", "index": index, "embedding": vector.tolist()}
                         for index, vector in enumerate(vectors)]}

    uvicorn.run(app, host=args.host, port=args.port)


if __name__ == "__main__":
    main()

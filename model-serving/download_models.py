"""Download local Qwen3-4B and BGE-M3 model snapshots."""

import argparse
from pathlib import Path


MODELS = {"llm": ("Qwen/Qwen3-4B", "qwen3-4b"), "embeddings": ("BAAI/bge-m3", "bge-m3")}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models-dir", type=Path, default=Path(__file__).resolve().parent / "models")
    parser.add_argument("--only", choices=["llm", "embeddings", "both"], default="both")
    args = parser.parse_args()
    from huggingface_hub import snapshot_download

    for kind, (repo_id, folder) in MODELS.items():
        if args.only not in ("both", kind):
            continue
        destination = args.models_dir / folder
        print(f"Downloading {repo_id} to {destination}", flush=True)
        snapshot_download(repo_id=repo_id, local_dir=destination)
        print(f"Ready: {destination.resolve()}", flush=True)


if __name__ == "__main__":
    main()

"""Generate application/.env for the local OpenAI-compatible servers."""

import argparse
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--llm-url", default="http://127.0.0.1:8000/v1")
    parser.add_argument("--embedding-url", default="http://127.0.0.1:8001/v1")
    parser.add_argument("--output", type=Path, default=ROOT / "application" / ".env")
    parser.add_argument("--force", action="store_true", help="Overwrite an existing file")
    args = parser.parse_args()
    if args.output.exists() and not args.force:
        parser.error(f"{args.output} already exists; use --force to replace it")
    template = (ROOT / "application" / ".env.example").read_text(encoding="utf-8")
    replacements = {
        "LLM_BASE_URL": args.llm_url,
        "LLM_MODEL": "Qwen/Qwen3-4B",
        "LLM_API_KEY": "not-required",
        "LLM_SSL_VERIFY": "true",
        "LLM_DISABLE_REASONING": "false",
        "EMBEDDING_BASE_URL": args.embedding_url,
        "EMBEDDING_MODEL": "BAAI/bge-m3",
        "EMBEDDING_API_KEY": "not-required",
        "EMBEDDING_SSL_VERIFY": "true",
    }
    lines = [f"{key}={replacements[key]}" if (key := line.split("=", 1)[0]) in replacements else line
             for line in template.splitlines()]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {args.output.resolve()}")


if __name__ == "__main__":
    main()

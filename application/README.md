# Museum guide application

This independently runnable Python CLI implements exhibit search, multi-turn follow-ups, persistent visitor interests, and personalized recommendations for the [Group 77 assignment](../README.md). It uses a generated 100-object Indian heritage catalogue, BGE-M3-compatible embeddings, normalized FAISS cosine search, SQLite, and an OpenAI-compatible chat model. See the [architecture diagrams](../docs/architecture.md).

## Scope and files

| Path | Responsibility |
| --- | --- |
| `app.py` | Interactive or single-message CLI, visitor ID and debug option. |
| `generate_dataset.py` | Selects Met CSV records; writes JSON inventory and PDF catalogue. |
| `build_index.py`, `semantic_search.py` | One PDF chunk per exhibit; embedding, FAISS indexing, and top-five retrieval. |
| `llm_client.py`, `embedding_client.py` | OpenAI Python clients configured from `.env`. |
| `museum_guide/chat.py` | Intent selection, session context, grounded answers, and error response. |
| `museum_guide/memory.py` | SQLite visitor interests with duplicate prevention. |
| `museum_guide/recommendations.py` | Searches saved interests, deduplicates exhibits, ranks five, and requests explanations. |
| `tests/evaluate.py` | Ten live scenarios with isolated visitor data and saved evidence. |
| `datasets/` | Generated inventory, PDF, index metadata, FAISS index, and optional SQLite database. |

## Prerequisites and data source

Use Python 3.11 or newer, plus reachable OpenAI-compatible chat and embedding endpoints. In [The Met Open Access repository](https://github.com/metmuseum/openaccess), select `MetObjects.csv`, use **Download raw file**, and save it as `../museum_data/MetObjects.csv`. The CSV is ignored by Git. The source is under [CC0 1.0](https://github.com/metmuseum/openaccess/blob/master/LICENSE). Selection requires Indian country or culture metadata, a public-domain flag, and fields needed for the catalogue. The generator deterministically selects 100 objects across six synthetic galleries; descriptions use recorded metadata and each record keeps its original Met collection link.

## Install and configure (PowerShell)

From `application/`:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Edit `.env` for the endpoint you will use. The clients read these variables from `.env` or the process environment:

| Variable | Purpose |
| --- | --- |
| `LLM_BASE_URL`, `LLM_MODEL`, `LLM_API_KEY` | OpenAI-compatible chat endpoint and model. |
| `EMBEDDING_BASE_URL`, `EMBEDDING_MODEL`, `EMBEDDING_API_KEY` | OpenAI-compatible embedding endpoint and model. |
| `LLM_SSL_VERIFY`, `EMBEDDING_SSL_VERIFY` | TLS certificate checks; default `true`. Set `false` only for controlled development endpoints with self-signed certificates, never for untrusted or production endpoints. |
| `LLM_TEMPERATURE`, `LLM_MAX_TOKENS` | Chat generation parameters. |
| `LLM_DISABLE_REASONING` | Sends `enable_thinking=false` through chat template options when supported by the server. |
| `SQLITE_DB_PATH` | SQLite interests file, relative to `application/` unless absolute. |

For existing external KServe/vLLM services, set their actual URLs, model names, and credentials; base URLs commonly end in `/v1`. For optional local Qwen3-4B and BGE-M3 servers, follow [model-serving/README.md](../model-serving/README.md). Its `generate_app_env.py` writes local settings only if `application/.env` does not already exist, unless called with `--force`. Preserve your external settings when switching temporarily. The current indexer and searcher use fixed paths under `datasets/`.

Check each configured endpoint:

```powershell
python llm_client.py "Welcome a visitor to an Indian heritage museum in one sentence"
python embedding_client.py "bronze sculpture" "Indian textile"
```

These commands make live inference requests and print a chat answer or embedding dimensions.

## Generate the catalogue and search index

```powershell
python generate_dataset.py
python build_index.py
python semantic_search.py "bronze sculpture"
```

The generator writes `datasets/exhibits.json` and `datasets/pdf/museum_exhibit_catalogue.pdf` with identical `MET-` IDs. The indexer extracts one chunk per ID from the PDF with pypdf, checks it against JSON, embeds batches of ten, normalizes vectors, and writes `datasets/exhibits.faiss` and `datasets/index_metadata.json`. Search prints the query and five cosine-scored results. `build_index.py` requires the embedding endpoint; rebuild the index if the PDF or embedding model changes. The FAISS file and SQLite database are ignored by Git.

## Run the CLI

```powershell
python app.py --visitor-id visitor-1
python app.py --visitor-id visitor-1 --message "Show me bronze sculptures"
python app.py --visitor-id visitor-1 --debug
```

In interactive mode, enter `exit` or `quit` to stop. `--debug` logs classified intent, topics, and exception tracebacks. Search and recommendation results, plus recent turns, stay in the current CLI process. Interests persist for the same visitor ID in SQLite; the one-message command starts a fresh session context each time.

A sample sequence from the [saved live transcript](../evidence/test-results/20261209T210445Z-bdcb9cd6-transcript.txt) is:

```text
You: Tell me about a bronze sculpture.
Guide: The exhibit "Stupa" (MET-37400) is a bronze sculpture from the 9th century, catalogued by The Metropolitan Museum of Art as sculpture. It is from India.
You: What material is the exhibit you just described?
Guide: The material of the exhibit "Stupa" (MET-37400) is bronze.
You: I am interested in bronze sculptures
Guide: Saved interests: bronze sculptures
You: I also like Indian textiles
Guide: Saved interests: Indian textiles
```

Then ask `Recommend exhibits for me` and `Why did you recommend the first exhibit?`. Actual LLM wording may differ. A new visitor without saved interests is asked for preferences.

## Evaluation and evidence

With configured live endpoints and an existing index, run:

```powershell
python tests/evaluate.py
```

The script uses a temporary SQLite database and unique evaluation visitor IDs. It validates catalogue IDs and metadata for search, follow-up, and recommendations, and records input, expected and actual result, execution time, and PASS/FAIL. It writes timestamped JSON and conversation transcripts in [`../evidence/test-results/`](../evidence/test-results/).

| Validated configuration | Saved evaluation |
| --- | --- |
| External KServe/vLLM chat (Nemotron reasoning model) and BGE-M3 embedding endpoints | [10/10 PASS, 18.420 seconds](../evidence/test-results/20261209T195642Z-2cdf1cbd-results.json); [run screenshot](../evidence/screenshots/11_functional_evaluation.png). |
| Local CUDA Qwen3-4B and BGE-M3 servers | [10/10 PASS, 17.484 seconds](../evidence/test-results/20261209T210445Z-bdcb9cd6-results.json); [run screenshot](../evidence/screenshots/18_local_model_evaluation.png). |

The ten checks cover semantic search, multi-turn follow-up, interest save/update, persistence after reopen, personalized recommendations, recommendation follow-up, no-interest recommendations, out-of-scope questions, empty input, and duplicate prevention. See [screenshots](../evidence/screenshots/) and [architecture](../docs/architecture.md).

## Known limitations

The catalogue contains 100 selected records, not The Met's full collection. Galleries are synthetic, and descriptions restate available CSV fields. Semantic retrieval does not enforce exact material matching: the recorded `bronze sculpture` search returned five valid catalogue IDs but only the first has bronze recorded as its material. The test checks for at least one bronze object, so its PASS result is not a top-five precision claim. Conversation history and selected exhibits are in memory and disappear on exit; only interests persist. The SQLite uniqueness rule prevents exact duplicates, not semantic equivalents. LLM intent and answer wording depend on the configured model; grounded prompts limit the supplied facts but do not independently verify the final text. An endpoint error produces a retry message, with no automatic endpoint failover. The saved evaluations are successful scenario runs, not comparative latency, cost, or reliability benchmarks.

## Team ownership

See [CONTRIBUTIONS.md](../CONTRIBUTIONS.md) for Group 77 ownership and contribution records. It currently contains placeholders; this README makes no individual attribution.

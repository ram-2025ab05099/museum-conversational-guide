# Museum Exhibit Conversational Guide

BITS Pilani WILP Conversational AI Assignment 1, Phase I · Group 77 · P47. Assignment levels: L1, L2, L3, L5 and L6.

## Objective and scope

This Python CLI helps a visitor search a 100-exhibit Indian heritage catalogue, ask follow-up questions, save interests by visitor ID, and receive five personalized exhibit recommendations with explanations. It uses OpenAI-compatible chat and embedding endpoints, BGE-M3 embeddings, a local FAISS index, and SQLite interest storage. The application has no web interface, authentication, or Kubernetes deployment code.

## Architecture and repository

`generate_dataset.py` selects records from The Met Open Access CSV and writes a JSON inventory and PDF catalogue with matching `MET-` exhibit IDs. `build_index.py` extracts one PDF chunk per exhibit, embeds it, and stores normalized vectors in FAISS. The CLI classifies each visitor request, searches or reads/writes interests, and generates answers from retrieved exhibit metadata. Recent turns and result lists live in the CLI process; interests persist in SQLite. See the [implementation diagrams and technology rationale](docs/architecture.md).

| Path | Contents |
| --- | --- |
| [`application/`](application/) | CLI, dataset generator, API clients, indexing, search, conversation, memory, recommendations, and evaluation script. |
| [`model-serving/`](model-serving/) | Optional Qwen3-4B and BGE-M3 download and local serving scripts. |
| [`museum_data/`](museum_data/) | Location for the original `MetObjects.csv`; the CSV is ignored and untracked. |
| [`docs/`](docs/) | Architecture and project documentation. |
| [`evidence/`](evidence/) | Saved screenshots, evaluation JSON, and conversation transcripts. |
| [`CONTRIBUTIONS.md`](CONTRIBUTIONS.md) | Contribution record. |

## Prerequisites and dataset

Use Python 3.11 or newer, an available OpenAI-compatible chat endpoint, and a BGE-M3-compatible embedding endpoint. Local model serving requires additional RAM, disk space, and optionally a CUDA GPU; follow [model-serving/README.md](model-serving/README.md) for standalone setup.

Open [The Metropolitan Museum of Art Open Access repository](https://github.com/metmuseum/openaccess), select `MetObjects.csv`, use **Download raw file**, and save it as `museum_data/MetObjects.csv`. The source is published under [CC0 1.0](https://github.com/metmuseum/openaccess/blob/master/LICENSE). The CSV is excluded from Git; generated exhibit records retain their Met source links. Gallery assignments are synthetic, and descriptions restate available metadata.

## Quick start (PowerShell)

Run these commands from the repository root after placing the CSV. Keep existing `application/.env` settings if you already have working endpoints.

```powershell
cd application
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
# Edit .env with your chat and embedding endpoint URLs, model names and API keys.
python generate_dataset.py
python build_index.py
python semantic_search.py "bronze sculpture"
python app.py --visitor-id demo-visitor
```

For external vLLM/KServe endpoints, set `LLM_BASE_URL`, `LLM_MODEL`, `LLM_API_KEY`, `EMBEDDING_BASE_URL`, `EMBEDDING_MODEL`, and `EMBEDDING_API_KEY` in `application/.env`; base URLs normally end in `/v1`. `LLM_SSL_VERIFY` and `EMBEDDING_SSL_VERIFY` default to `true`. Disable verification only for controlled development endpoints with self-signed certificates, never for untrusted or production endpoints. `LLM_TEMPERATURE`, `LLM_MAX_TOKENS`, and `LLM_DISABLE_REASONING` control chat generation. Set `SQLITE_DB_PATH` for visitor interests. For local inference, use the scripts and environment generator in [model-serving/README.md](model-serving/README.md); it does not overwrite an existing `.env` unless forced. The index files are written to `application/datasets/`; rebuild after changing the catalogue or embedding model.

## Example interaction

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

These lines are from a [saved evaluation transcript](evidence/test-results/20261209T210445Z-bdcb9cd6-transcript.txt); model wording can vary. Ask `Recommend exhibits for me` after saving interests, then `Why did you recommend the first exhibit?` for a recommendation follow-up.

## Evaluation and limitations

With both endpoints running and the index built, run `python tests/evaluate.py` from `application/`. It creates isolated temporary visitor data and writes results JSON and a transcript under `evidence/test-results/`.

| Validated configuration | Saved evaluation |
| --- | --- |
| External KServe/vLLM chat (Nemotron reasoning model) and BGE-M3 embedding endpoints | [10/10 PASS, 18.420 seconds](evidence/test-results/20261209T195642Z-2cdf1cbd-results.json); [run screenshot](evidence/screenshots/11_functional_evaluation.png). |
| Local CUDA Qwen3-4B and BGE-M3 servers | [10/10 PASS, 17.484 seconds](evidence/test-results/20261209T210445Z-bdcb9cd6-results.json); [run screenshot](evidence/screenshots/18_local_model_evaluation.png). |

The checks cover search, follow-ups, interest storage, persistence, recommendations, out-of-scope input, empty input, and duplicate prevention. See [evidence](evidence/) for transcripts and other screenshots. These are scenario timings, not comparative service latency or reliability benchmarks.

Conversation context ends when the CLI process exits; only saved interests persist. The 100-object catalogue is a selected subset of The Met data, and gallery names are synthetic. Semantic search does not guarantee exact material matches: for the recorded `bronze sculpture` query, only one of the top five objects has bronze recorded as its material, although the retrieval check passed because it requires at least one bronze object. LLM responses depend on the configured endpoint and may vary; the application asks for grounded answers but does not independently fact-check generated prose. The local model servers are optional and CPU inference can be slow. See [application/README.md](application/README.md) for detailed commands and configuration.

## Team ownership

The agreed Group 77 responsibility allocation, verified Git authorship, source/evidence map and remaining attribution limits are in [CONTRIBUTIONS.md](CONTRIBUTIONS.md). The technical report is available as an [editable DOCX](docs/Group_77_A1_PhaseI_Report.docx) and [submission PDF](docs/Group_77_A1_PhaseI_Report.pdf). [STREAM_LINK.txt](STREAM_LINK.txt) provides the Microsoft Stream demonstration, its 15:27 duration and four member segments; [VIDEO_TIMESTAMPS.txt](VIDEO_TIMESTAMPS.txt) records the measured duration and boundaries. The [Git history export](evidence/git_commit_history.txt) lists commit authors and changed files. [DECLARATIONS.md](DECLARATIONS.md) records the contribution and AI-use declarations. [GITHUB_LINK.txt](GITHUB_LINK.txt) contains the repository URL. GitHub: https://github.com/ram-2025ab05099/museum-conversational-guide.

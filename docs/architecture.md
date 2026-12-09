# Museum Exhibit Conversational Guide: implemented architecture

This document describes the current Python CLI and its optional local model servers. The application uses endpoint settings from `application/.env` or process environment, so the same code can call external inference services or the scripts in `model-serving/`. There is no web UI, API server for the application, or Kubernetes deployment manifest in this repository.

## 1. System and components

```mermaid
flowchart LR
    Visitor[Visitor at terminal] --> CLI[app.py CLI]
    CLI --> Chat[museum_guide/chat.py<br/>MuseumConversation]
    Chat --> Memory[museum_guide/memory.py<br/>VisitorInterestStore]
    Memory <--> DB[(SQLite visitor_interests)]
    Chat --> Search[semantic_search.py<br/>top 5 cosine matches]
    Chat --> Recommend[museum_guide/recommendations.py<br/>deduplicate and rank]
    Recommend --> Memory
    Recommend --> Search
    Chat --> LLM[llm_client.py<br/>OpenAI chat client]
    Recommend --> LLM
    Search --> Embed[embedding_client.py<br/>OpenAI embedding client]
    Search --> Index[(FAISS IndexFlatIP)]
    Search --> Meta[(index_metadata.json)]
    LLM --> ChatAPI[OpenAI-compatible chat endpoint]
    Embed --> EmbAPI[OpenAI-compatible embeddings endpoint]
    CSV[MetObjects.csv<br/>present locally; ignored and untracked] --> Generator[generate_dataset.py]
    Generator --> JSON[(datasets/exhibits.json)]
    Generator --> PDF[(museum_exhibit_catalogue.pdf)]
    PDF --> Builder[build_index.py<br/>pypdf chunks by exhibit ID]
    JSON --> Builder
    Builder --> Embed
    Builder --> Index
    Builder --> Meta
```

The CLI accepts `--visitor-id` and either an interactive sequence or one `--message`. `MuseumConversation` owns the in-process history, last search results, and last recommendations for that CLI session. SQLite persists interests by visitor ID across sessions; a unique `(visitor_id, interest)` constraint prevents exact duplicates. `museum_data/MetObjects.csv` is present in the workspace, is matched by `.gitignore`, and is not in `git ls-files` as checked for this document. The data generator selects 100 Met objects and writes matching exhibit IDs to JSON and PDF. The index builder extracts one PDF chunk per ID, embeds it, normalizes vectors, and writes a FAISS inner-product index plus JSON metadata. Search normalizes the query vector and returns five cosine-scored exhibit records. Recommendation searches each saved interest, retains each exhibit's best score, ranks unique IDs, and asks the LLM for a short explanation of each of the top five.

## 2. Conversational workflow

```mermaid
flowchart TD
    Input["Visitor ID and input"] --> Empty{"Empty input?"}
    Empty -- Yes --> AskInput["Return input prompt immediately"]
    Empty -- No --> Intent["Identify intent and topics: direct rules or LLM JSON"]
    Intent --> Goal{"Select action with if / elif"}
    Goal -- Save interest --> Write["SQLite INSERT OR IGNORE"]
    Goal -- List interests --> Read["SQLite SELECT by visitor ID"]
    Goal -- Recommend --> HasInterests{"Saved interests?"}
    HasInterests -- No --> AskPrefs["Ask for preferences"]
    HasInterests -- Yes --> EachInterest["Semantic search per interest"]
    EachInterest --> Rank["Deduplicate IDs and rank top five"]
    Rank --> RecFound{"Any matches?"}
    RecFound -- No --> NoRecs["Return no matches message"]
    RecFound -- Yes --> Explain["LLM explains each match"]
    Explain --> SaveRecs["Write last_exhibits and last_recommendations"]
    Goal -- Search --> Retrieve["Embed query; FAISS top five; load metadata"]
    Retrieve --> Found{"Any matches?"}
    Found -- No --> NoResults["Return no matches message"]
    Found -- Yes --> Answer["LLM answer from exhibit records"]
    Answer --> SaveResults["Write last_exhibits"]
    Goal -- Follow-up --> Ordinal{"Ordinal recommendation reference?"}
    Ordinal -- Yes --> ReadRecs["Read selected item from last_recommendations"]
    ReadRecs --> InRange{"Item exists?"}
    InRange -- No --> MissingOrdinal["Return ordinal out-of-range message"]
    InRange -- Yes --> ReadInterest["Read saved interests from SQLite"]
    ReadInterest --> AnswerSelected["LLM answer from selected item and interests"]
    Ordinal -- No --> ReadResults["Read last_exhibits, or search if absent"]
    ReadResults --> Answer
    Goal -- Unrelated --> Scope["Return catalogue scope message"]
    Write --> History["Append visitor and guide turns to session history"]
    Read --> History
    AskPrefs --> History
    NoRecs --> History
    NoResults --> History
    MissingOrdinal --> History
    SaveRecs --> History
    SaveResults --> History
    AnswerSelected --> History
    Scope --> History
    History --> Output["CLI response"]
    Intent -. Exception .-> Failure["Log traceback; create retry message"]
    Goal -. Exception during action .-> Failure
    Failure --> History
    AskInput --> Output
```

Intent identification uses direct rules for explicit first-person interests, recommendation keywords, and ordinal references after recommendations; other messages use an LLM response parsed as JSON. The selected action is ordinary conditional code, not a separate planner. Search results are written to `last_exhibits`; recommendations are written to both `last_exhibits` and `last_recommendations`. An ordinary follow-up reads `last_exhibits`; an ordinal recommendation follow-up reads the selected item from `last_recommendations` and interests from SQLite. A search or ordinary follow-up supplies recent session turns and retrieved exhibit fields to the LLM. An ordinal recommendation follow-up supplies only the chosen recommendation and saved interests. Conversation history and both exhibit lists are in memory and end with the CLI process; only interests persist.

`respond()` returns immediately for empty input, before its `try` block and without appending history. Exceptions during intent classification or action execution are caught by one `except Exception`: it logs a traceback, creates a retry message, then appends the visitor and guide turns to history. The CLI constructs `VisitorInterestStore` before calling `respond()`, so a database initialization failure at startup is outside this catch. No automatic retry or fallback endpoint is implemented.

## 3. Deployment choices

```mermaid
flowchart LR
    subgraph Workstation[Application process on visitor workstation]
        CLI[Python CLI and workflow]
        Files[(PDF, JSON metadata,<br/>FAISS index, SQLite)]
        Config[application/.env or<br/>process environment]
        CLI <--> Files
        Config --> CLI
    end
    subgraph External[Existing external Kubernetes inference]
        KServe[KServe / vLLM endpoints<br/>managed outside this repository]
    end
    subgraph Local[Optional standalone local inference]
        Qwen[serve_llm.py<br/>FastAPI + Transformers<br/>Qwen3-4B]
        BGE[serve_embeddings.py<br/>FastAPI + SentenceTransformers<br/>BGE-M3]
        Weights[(Hugging Face model snapshots<br/>model-serving/models)]
        Weights --> Qwen
        Weights --> BGE
    end
    CLI -- OpenAI-compatible HTTPS<br/>chat and embeddings --> KServe
    CLI -- OpenAI-compatible HTTP chat --> Qwen
    CLI -- OpenAI-compatible HTTP embeddings --> BGE
```

`llm_client.py` calls `/v1/chat/completions`; `embedding_client.py` calls `/v1/embeddings`. Both use the OpenAI Python client, configurable base URL, model name, API key, and SSL verification. Chat temperature and maximum tokens also come from environment variables. The external Kubernetes endpoints are existing inference services accessed by URL; this repository does not create or manage their Kubernetes resources. The optional local scripts expose those same routes through FastAPI and Uvicorn, with PyTorch model execution on CPU or CUDA. `download_models.py` saves Qwen3-4B and BGE-M3 snapshots under the ignored `model-serving/models/` directory. `generate_app_env.py` can write local URLs to `application/.env`, but refuses to overwrite an existing file unless `--force` is supplied. The application can continue using its external endpoint configuration without the local servers.

## Technology selection and observed tradeoffs

| Choice | Why it fits this implementation | Evidence and limit |
| --- | --- | --- |
| Python CLI with in-process context | Keeps each visitor's current turns and selected exhibit lists available for follow-ups without another service. | The live evaluation's multi-turn search and recommendation follow-up checks passed; context is lost when the CLI process exits. |
| SQLite for interests | A local file persists interests across restarts and enforces exact duplicate prevention with a unique constraint. | In the latest live run, persistence, interest update, and duplicate checks passed in 0.941 s, 0.012 s, and 0.001 s respectively. These timings include the test logic and are not isolated database benchmarks. |
| BGE-M3 embeddings plus normalized FAISS `IndexFlatIP` | The existing 100-exhibit catalogue can be searched by cosine score with a simple local index; model inference can be remote or local. | The latest live semantic-search check passed in 0.417 s. It measured one configured endpoint and query, not a latency guarantee. |
| OpenAI-compatible chat and embedding clients | Endpoint URLs and model names can be switched through environment variables without changing the workflow. External inference avoids local model loading; local inference avoids dependence on an external serving bill or cluster, while requiring local compute and model storage. | The two deployment paths use the same client interfaces. The evaluation files do not measure monetary cost or compare local and external latency directly. |
| LLM intent parsing, grounded answers, and recommendation explanations | Supports varied visitor wording while constraining answer prompts to catalogue fields and saved interests. | The latest live run passed 10/10 checks in 17.484 s total; the search-and-follow-up scenario took 6.131 s and recommendations took 6.198 s. These are scenario times, not per-request service latency. One successful run does not establish failure rates. |

The cited measurements come from [`evidence/test-results/20261209T210445Z-bdcb9cd6-results.json`](../evidence/test-results/20261209T210445Z-bdcb9cd6-results.json). Another saved live run, [`20261209T195642Z-2cdf1cbd-results.json`](../evidence/test-results/20261209T195642Z-2cdf1cbd-results.json), also recorded 10/10 passes in 18.420 s. Reliability beyond those recorded runs and monetary cost were not evaluated.

# Application

Python CLI skeleton for the museum exhibit guide. It is intended to run with either local or external OpenAI-compatible chat and embedding endpoints. Planned components are BGE-M3 embeddings, FAISS search, SQLite visitor memory, and synthetic JSON exhibit data.

## Conversational CLI

```powershell
cd application
python app.py --visitor-id visitor-1
```

Ask exhibit questions, follow up on results, save interests, list saved interests, or ask for recommendations based on those interests. Type `exit` to quit. For one question, use `python app.py --visitor-id visitor-1 --message "Show me bronze sculptures"`. Add `--debug` to show classified intents, extracted topics, and exception tracebacks. Build the FAISS index first and configure the LLM and embedding endpoints in `.env`. Conversation context lasts for the CLI session; saved interests persist in SQLite.

## Planned setup

Create a virtual environment, install `requirements.txt`, and copy `.env.example` to `.env` before implementing the modules. Set endpoint URLs, model names, and API keys in `.env` or process environment. Local and external endpoints use the same variables.

Visitor records and indexes should be generated at runtime and kept out of Git. The exhibit inventory is generated from the source CSV under `datasets/`.

## Exhibit dataset

Run `python generate_dataset.py` from this directory to rebuild `datasets/exhibits.json` and `datasets/pdf/museum_exhibit_catalogue.pdf` from `../museum_data/MetObjects.csv`. The script selects 100 public-domain records with Indian country or culture metadata, using fixed gallery quotas and stable ordering. Exhibit IDs use the Met Object ID prefixed with `MET-` in both outputs. Gallery labels are synthetic. Descriptions and topics use only fields present in the CSV.

Source: [The Metropolitan Museum of Art Open Access CSV](https://github.com/metmuseum/openaccess). The Met publishes its Open Access dataset under [CC0 1.0](https://github.com/metmuseum/openaccess/blob/master/LICENSE). The original CSV is excluded from Git; generated catalogue records retain a link to each object's Met collection page. See also [The Met's Open Access policy](https://www.metmuseum.org/hubs/open-access).

## API client smoke checks

After setting the endpoint variables in `.env` (or the process environment), run `python llm_client.py "Tell me about museum objects"` and `python embedding_client.py "bronze sculpture" "woven textile"`. These commands make real API requests and display the chat response or embedding dimensions. Base URLs should include `/v1` for typical OpenAI-compatible vLLM servers. The same variables work for local and external endpoints.

## Catalogue semantic search

From `application/`, run `python build_index.py` to extract one chunk per exhibit from the generated PDF, embed the chunks, and save `datasets/exhibits.faiss` plus `datasets/index_metadata.json`. Then run `python semantic_search.py "bronze sculpture"` to print the five closest exhibits and cosine similarity scores. Indexing requires the configured embedding endpoint; rebuild the index if the PDF or embedding model changes.

## Visitor interests

Set `SQLITE_DB_PATH` in `.env` to choose the SQLite database file. From `application/`, run `python -m museum_guide.memory` for a standalone save, reopen, retrieve, and clear demonstration using a temporary database.

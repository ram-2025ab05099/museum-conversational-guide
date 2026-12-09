# Application

Python CLI skeleton for the museum exhibit guide. It is intended to run with either local or external OpenAI-compatible chat and embedding endpoints. Planned components are BGE-M3 embeddings, FAISS search, SQLite visitor memory, and synthetic JSON exhibit data.

## Current placeholder

```powershell
cd application
python app.py
```

The command currently prints a placeholder message and exits. No API or model is required at this stage.

## Planned setup

Create a virtual environment, install `requirements.txt`, and copy `.env.example` to `.env` before implementing the modules. Set endpoint URLs, model names, and API keys in `.env` or process environment. Local and external endpoints use the same variables.

Synthetic exhibit records belong in `data/exhibits.json`; visitor records and indexes should be generated at runtime and kept out of Git.

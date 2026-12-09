# Local model serving

These scripts download [Qwen3-4B](https://huggingface.co/Qwen/Qwen3-4B) and [BGE-M3](https://huggingface.co/BAAI/bge-m3), then expose the two OpenAI-compatible routes used by the application. They are optional: existing external LLM and embedding endpoints continue to work through `application/.env`.

## Prerequisites

Use Python 3.11 or newer, sufficient disk space for both model snapshots, and substantial RAM for Qwen3-4B. CPU serving is supported but generation may be slow. A CUDA-capable GPU with a matching PyTorch installation can be used instead. Follow the [PyTorch installation selector](https://pytorch.org/get-started/locally/) for your platform; install PyTorch before the remaining requirements. Qwen3 requires Transformers 4.51 or newer. The scripts bind to localhost by default and use no API key.

## Install and download

From `model-serving/` in PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install torch --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r requirements.txt
python download_models.py
```

The download command writes weights under `model-serving/models/`, which is ignored by Git. It can be narrowed with `--only llm` or `--only embeddings`. Hugging Face access uses your existing login or `HF_TOKEN` when needed; no token is written to the application config.

## Start local endpoints

Run these in separate terminals, from `model-serving/` with the virtual environment active:

```powershell
python serve_llm.py --device cpu --port 8000
python serve_embeddings.py --device cpu --port 8001
```

Use `--device cuda` on a compatible GPU, or omit `--device` for automatic selection. The routes are `http://127.0.0.1:8000/v1/chat/completions` and `http://127.0.0.1:8001/v1/embeddings`. The model names are `Qwen/Qwen3-4B` and `BAAI/bge-m3`. The local Qwen endpoint always disables thinking and returns only complete final answers.

## Connect the application

```powershell
python generate_app_env.py
cd ..\application
python llm_client.py "What is a museum exhibit?"
python embedding_client.py "bronze sculpture"
```

The generator fills `application/.env` from `.env.example` and refuses to overwrite an existing file. To replace an existing local configuration intentionally, pass `--force`. If you already use external endpoints, keep your current `.env`; these serving scripts are not required. After switching embedding models, rebuild the FAISS index with `python build_index.py`.

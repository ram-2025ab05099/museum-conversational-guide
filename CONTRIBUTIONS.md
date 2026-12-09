# Contributions and presentation allocation

The following technical responsibilities and slide ranges are the agreed Group 77 allocation. The file and evidence references map each scope to the repository; they do not independently establish who implemented a file or authored a commit. Individual implementation ownership, completion percentages, commit attribution, coordinator details and actual video timestamps remain pending verification.

| Member | Registration number | Email | Allocated technical responsibility | Presentation | Implementation ownership | Completion | Commit attribution |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Gunjan Jain | 2025AB05216 | 2025ab05216@wilp.bits-pilani.ac.in | Problem definition, requirements, use-case analysis, dataset preparation and catalogue generation | Slides 1–4 | [PENDING VERIFICATION] | [PENDING] | [PENDING] |
| Deepanshu Ahuja | 2025AA05711 | 2025aa05711@wilp.bits-pilani.ac.in | LLM integration, embedding integration, PDF chunking, FAISS indexing and semantic retrieval | Slides 5–7 | [PENDING VERIFICATION] | [PENDING] | [PENDING] |
| Jandyala Sasanka | 2025AA05970 | 2025aa05970@wilp.bits-pilani.ac.in | Intent classification, conversational workflow, session context, persistent memory and personalized recommendations | Slides 8–10 | [PENDING VERIFICATION] | [PENDING] | [PENDING] |
| Ramamurthy S. | 2025AB05099 | 2025ab05099@wilp.bits-pilani.ac.in | Overall system architecture, deployment architecture, standalone model serving, system integration, functional evaluation and limitations | Slides 11–14 | [PENDING VERIFICATION] | [PENDING] | [PENDING] |

## Scope-to-repository and evidence map

| Allocated presenter | Relevant source files and functions | Execution or document evidence |
| --- | --- | --- |
| Gunjan Jain | `application/generate_dataset.py`: `eligible`, `gallery_for`, `build_record`, `select_records`, `write_pdf`, `main`; `application/datasets/exhibits.json`; `application/datasets/pdf/museum_exhibit_catalogue.pdf`; report §3 requirements and use cases | Generated JSON/PDF catalogue; `evidence/screenshots/04_faiss_index_generation.png` shows the downstream 100-exhibit catalogue index. The original `museum_data/MetObjects.csv` is excluded from Git. |
| Deepanshu Ahuja | `application/llm_client.py`: `chat_completion`; `application/embedding_client.py`: `embed_texts`, `embed_text`; `application/build_index.py`: `extract_chunks`, `main`; `application/semantic_search.py`: `semantic_search` | `evidence/screenshots/02_llm_inference.png`, `03_embedding_inference.png`, `04_faiss_index_generation.png`, `05_semantic_search.png`, `16_local_embedding_inference.png`; both evaluation JSON files, T01 and T02. |
| Jandyala Sasanka | `application/museum_guide/chat.py`: `MuseumConversation._classify`, `_grounded_answer`, `respond`; `application/museum_guide/memory.py`: `VisitorInterestStore`; `application/museum_guide/recommendations.py`: `recommend_exhibits`; `application/app.py` CLI routing | `evidence/screenshots/06_visitor_memory.png`, `07_conversational_workflow..png`, `08_persistent_conversation_memory.png`, `09_personalized_recommendations.png`, `10_recommendations_without_interests.png`; both evaluation JSON/transcript files, T02–T10. |
| Ramamurthy S. | `docs/architecture.md`; `model-serving/serve_llm.py`, `serve_embeddings.py`, `download_models.py`, `generate_app_env.py`; `application/app.py` integration; `application/tests/evaluate.py`: `record`, `matches_catalogue`, `main` | `evidence/screenshots/11_functional_evaluation.png`, `12_local_model_download.png` through `18_local_model_evaluation.png`; both timestamped evaluation JSON/transcript pairs; report §§4 and 7. |

Coordinator: [PENDING VERIFICATION]. Actual video timestamps: [PENDING VERIFICATION].

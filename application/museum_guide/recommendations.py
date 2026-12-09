"""Personalized recommendations from saved interests and catalogue search."""

import json

from llm_client import chat_completion
from semantic_search import semantic_search


def recommend_exhibits(visitor_id: str, store, top_k: int = 5) -> list[dict]:
    """Return unique, scored exhibits with a short explanation for each."""
    interests = store.get_interests(visitor_id)
    if not interests:
        return []

    by_id = {}
    for interest in interests:
        for exhibit in semantic_search(interest, top_k=top_k):
            exhibit_id = exhibit["exhibit_id"]
            if exhibit_id not in by_id or exhibit["similarity_score"] > by_id[exhibit_id]["similarity_score"]:
                by_id[exhibit_id] = exhibit
    ranked = sorted(by_id.values(), key=lambda item: (-item["similarity_score"], item["exhibit_id"]))[:top_k]

    for exhibit in ranked:
        evidence = {key: exhibit[key] for key in ("exhibit_id", "name", "gallery", "period", "category", "material", "description")}
        prompt = (
            "In one short sentence, explain why this exhibit may match the visitor's saved interests. "
            "Use only the supplied exhibit metadata and interests; do not invent facts.\n"
            f"Saved interests: {json.dumps(interests, ensure_ascii=False)}\n"
            f"Exhibit: {json.dumps(evidence, ensure_ascii=False)}"
        )
        exhibit["explanation"] = chat_completion(prompt, "You are a concise museum guide. Use only supplied facts.")
    return ranked

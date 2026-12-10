"""Run five live semantic searches and display the ranked exhibits."""

import json
import math
import sys
from pathlib import Path


APP_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP_DIR))

from semantic_search import semantic_search  # noqa: E402


QUERIES = (
    "bronze sculptures", "Indian textiles", "paintings", "jewellery", "pottery",
)
CATALOGUE = {item["exhibit_id"]: item for item in json.loads(
    (APP_DIR / "datasets" / "exhibits.json").read_text(encoding="utf-8")
)}


def main():
    passed_count = 0
    for query in QUERIES:
        print(f"\nQuery: {query}")
        print("Expected: five unique catalogue IDs, valid cosine scores in descending order, matching metadata.")
        try:
            results = semantic_search(query)
            ids = [item["exhibit_id"] for item in results]
            scores = [item["similarity_score"] for item in results]
            for rank, item in enumerate(results, 1):
                print(f"  {rank}. {item['exhibit_id']} | {item['name']} | {item['material']} | "
                      f"score={item['similarity_score']:.4f}")
            valid = (
                len(results) == 5
                and len(ids) == len(set(ids))
                and all(item_id in CATALOGUE for item_id in ids)
                and all(CATALOGUE[item["exhibit_id"]]["name"] == item["name"] for item in results)
                and all(math.isfinite(score) and -1.0001 <= score <= 1.0001 for score in scores)
                and scores == sorted(scores, reverse=True)
            )
            print(f"Observed: {len(results)} results; {len(set(ids))} unique IDs; "
                  f"scores={', '.join(f'{score:.4f}' for score in scores)}")
            print(f"Status: {'PASS' if valid else 'FAIL'}")
            if valid:
                passed_count += 1
        except Exception as error:
            print(f"Observed: {type(error).__name__}: {error}")
            print("Status: FAIL")
    print("\nManual relevance assessment: review the displayed names and materials for each query.")
    print(f"Passed: {passed_count}/{len(QUERIES)}")
    return 0 if passed_count == len(QUERIES) else 1


if __name__ == "__main__":
    raise SystemExit(main())

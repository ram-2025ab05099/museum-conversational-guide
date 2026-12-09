"""Run live, isolated end-to-end checks and save observed results."""

import json
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory


APP_DIR = Path(__file__).resolve().parents[1]
ROOT = APP_DIR.parent
sys.path.insert(0, str(APP_DIR))

from museum_guide.chat import MuseumConversation  # noqa: E402
from museum_guide.memory import VisitorInterestStore  # noqa: E402
from semantic_search import semantic_search  # noqa: E402


CATALOGUE = {item["exhibit_id"]: item for item in json.loads(
    (APP_DIR / "datasets" / "exhibits.json").read_text(encoding="utf-8")
)}
OUTPUT = ROOT / "evidence" / "test-results"
RESULTS = []
TRANSCRIPT = []


def record(test_id, input_text, expected, check):
    start = time.perf_counter()
    try:
        actual, passed = check()
        status = "PASS" if passed else "FAIL"
    except Exception as error:
        actual, status = f"{type(error).__name__}: {error}", "FAIL"
    result = {
        "test_id": test_id,
        "input": input_text,
        "expected_result": expected,
        "actual_result": actual,
        "execution_time_seconds": round(time.perf_counter() - start, 3),
        "status": status,
    }
    RESULTS.append(result)
    TRANSCRIPT.append(f"[{test_id}] {input_text}\nExpected: {expected}\nActual: {json.dumps(actual, ensure_ascii=False)}\nStatus: {status}\n")
    print(f"{test_id}: {status} ({result['execution_time_seconds']:.2f}s)", flush=True)


def matches_catalogue(item):
    source = CATALOGUE.get(item.get("exhibit_id"))
    return bool(source and all(item.get(key) == source[key] for key in
                               ("name", "gallery", "period", "category", "material", "description")))


def main():
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:8]
    with TemporaryDirectory(prefix="museum-evaluation-") as directory:
        db_path = Path(directory) / "visitor_interests.sqlite3"
        store = VisitorInterestStore(db_path)
        visitor = f"eval-{run_id}"
        conversation = MuseumConversation(visitor, store)

        def search_check():
            exhibits = semantic_search("bronze sculpture")
            actual = [{"exhibit_id": item["exhibit_id"], "name": item["name"], "material": item["material"],
                       "similarity_score": item["similarity_score"]} for item in exhibits]
            passed = (len(exhibits) == 5 and len({item["exhibit_id"] for item in exhibits}) == 5
                      and all(matches_catalogue(item) for item in exhibits)
                      and any("bronze" in item["material"].lower() for item in exhibits))
            return actual, passed

        record("T01", "semantic_search('bronze sculpture')",
               "Five unique catalogue IDs with matching metadata; at least one bronze object", search_check)

        def follow_up_check():
            question = "Tell me about a bronze sculpture."
            first_reply = conversation.respond(question)
            exhibits = conversation.last_exhibits
            follow_reply = conversation.respond("What material is the exhibit you just described?")
            expected_item = exhibits[0] if exhibits else None
            actual = {"turns": [{"user": question, "guide": first_reply},
                                {"user": "What material is the exhibit you just described?", "guide": follow_reply}],
                      "first_exhibit_id": expected_item["exhibit_id"] if expected_item else None}
            passed = bool(expected_item and matches_catalogue(expected_item)
                          and expected_item["exhibit_id"] in first_reply
                          and expected_item["material"].lower() in follow_reply.lower())
            return actual, passed

        record("T02", "Search, then ask about the exhibit's material",
               "Follow-up uses the previous catalogue exhibit and states its recorded material", follow_up_check)

        def save_check():
            turns = []
            for message in ("I am interested in bronze sculptures", "I also like Indian textiles"):
                turns.append({"user": message, "guide": conversation.respond(message)})
            interests = store.get_interests(visitor)
            return {"turns": turns, "stored_interests": interests}, (
                interests == ["bronze sculptures", "Indian textiles"]
                and all("Saved interests:" in turn["guide"] for turn in turns)
            )

        record("T03", "State two interests over two turns",
               "Both interests saved and confirmed", save_check)

        def persistence_check():
            reopened = VisitorInterestStore(db_path)
            fresh_conversation = MuseumConversation(visitor, reopened)
            reply = fresh_conversation.respond("What are my saved interests?")
            interests = reopened.get_interests(visitor)
            return {"guide": reply, "interests_after_reopen": interests}, (
                interests == ["bronze sculptures", "Indian textiles"]
                and all(interest in reply for interest in interests)
            )

        record("T04", "Reopen SQLite and ask for saved interests",
               "Both previously saved interests persist and are reported", persistence_check)

        def recommendation_check():
            reply = conversation.respond("Recommend exhibits for me")
            exhibits = conversation.last_recommendations
            actual = {"guide": reply, "exhibits": [
                {"exhibit_id": item["exhibit_id"], "similarity_score": item["similarity_score"],
                 "explanation": item.get("explanation", "")} for item in exhibits
            ]}
            passed = (len(exhibits) == 5 and len({item["exhibit_id"] for item in exhibits}) == 5
                      and all(matches_catalogue(item) and item.get("explanation") for item in exhibits)
                      and all(item["exhibit_id"] in reply for item in exhibits))
            return actual, passed

        record("T05", "Recommend exhibits for me",
               "Five unique catalogue exhibits, each explained and shown to the visitor", recommendation_check)

        def recommendation_follow_up_check():
            message = "Why did you recommend the first exhibit?"
            reply = conversation.respond(message)
            selected = conversation.last_recommendations[0] if conversation.last_recommendations else None
            actual = {"user": message, "guide": reply,
                      "selected_exhibit_id": selected["exhibit_id"] if selected else None}
            passed = bool(selected and matches_catalogue(selected)
                          and selected["exhibit_id"] in reply
                          and (selected["name"].lower() in reply.lower()
                               or selected["period"].lower() in reply.lower()
                               or selected["material"].lower() in reply.lower()
                               or selected["category"].lower() in reply.lower()))
            return actual, passed

        record("T06", "Why did you recommend the first exhibit?",
               "Answer names the first recommended catalogue ID and a recorded detail", recommendation_follow_up_check)

        def no_interests_check():
            fresh = MuseumConversation(f"empty-{run_id}", store)
            reply = fresh.respond("Recommend exhibits")
            return {"guide": reply, "recommendation_count": len(fresh.last_recommendations)}, (
                not fresh.last_recommendations and "preferences" in reply.lower()
            )

        record("T07", "New visitor: Recommend exhibits",
               "Asks for preferences without producing recommendations", no_interests_check)

        def out_of_scope_check():
            fresh = MuseumConversation(f"scope-{run_id}", store)
            reply = fresh.respond("What is the weather forecast in Mumbai tomorrow?")
            return {"guide": reply}, (
                "museum catalogue" in reply.lower() and not fresh.last_exhibits
            )

        record("T08", "What is the weather forecast in Mumbai tomorrow?",
               "Redirects to museum catalogue without searching", out_of_scope_check)

        def empty_check():
            reply = conversation.respond("   ")
            return {"guide": reply}, "Please enter" in reply

        record("T09", "Whitespace-only input", "Requests a museum question or interest", empty_check)

        def duplicate_check():
            reply = conversation.respond("I am interested in bronze sculptures")
            interests = store.get_interests(visitor)
            return {"guide": reply, "stored_interests": interests}, (
                interests.count("bronze sculptures") == 1 and len(interests) == 2
            )

        record("T10", "Repeat: I am interested in bronze sculptures",
               "Only one stored row for the repeated interest", duplicate_check)

    OUTPUT.mkdir(parents=True, exist_ok=True)
    results_path = OUTPUT / f"{run_id}-results.json"
    transcript_path = OUTPUT / f"{run_id}-transcript.txt"
    results_path.write_text(json.dumps({"run_id": run_id, "results": RESULTS}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    transcript_path.write_text("\n".join(TRANSCRIPT), encoding="utf-8")
    print(f"Passed: {sum(item['status'] == 'PASS' for item in RESULTS)}/{len(RESULTS)}")
    print(f"Results: {results_path}")
    print(f"Transcript: {transcript_path}")
    return 0 if all(item["status"] == "PASS" for item in RESULTS) else 1


if __name__ == "__main__":
    raise SystemExit(main())

"""Check live multi-turn conversation, SQLite memory and recommendations."""

import json
import sys
import uuid
from pathlib import Path
from tempfile import TemporaryDirectory


APP_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP_DIR))

from museum_guide.chat import MuseumConversation  # noqa: E402
from museum_guide.memory import VisitorInterestStore  # noqa: E402


CATALOGUE = {item["exhibit_id"]: item for item in json.loads(
    (APP_DIR / "datasets" / "exhibits.json").read_text(encoding="utf-8")
)}


def report(label, expected, observed, passed):
    print(f"\n{label}: {'PASS' if passed else 'FAIL'}")
    print(f"Expected: {expected}")
    print(f"Observed: {observed}")
    return passed


def main():
    checks = []
    with TemporaryDirectory(prefix="museum-conversation-test-") as directory:
        db_path = Path(directory) / "interests.sqlite3"
        store = VisitorInterestStore(db_path)
        visitor = f"test-{uuid.uuid4().hex}"
        other_visitor = f"other-{uuid.uuid4().hex}"
        conversation = MuseumConversation(visitor, store)

        try:
            first = conversation.respond("Tell me about a bronze sculpture.")
            exhibit = conversation.last_exhibits[0] if conversation.last_exhibits else None
            follow = conversation.respond("What material is the exhibit you just described?")
            valid = bool(exhibit and exhibit["exhibit_id"] in CATALOGUE
                         and exhibit["exhibit_id"] in first
                         and exhibit["material"].lower() in follow.lower())
            checks.append(report("Multi-turn context", "Follow-up uses the previously retrieved exhibit and its catalogue material",
                                 f"first={first!r}; follow-up={follow!r}; exhibit={exhibit['exhibit_id'] if exhibit else None}", valid))
        except Exception as error:
            checks.append(report("Multi-turn context", "Grounded follow-up", f"{type(error).__name__}: {error}", False))

        save_one = conversation.respond("I am interested in bronze sculptures")
        save_two = conversation.respond("I also like Indian textiles")
        other_reply = MuseumConversation(other_visitor, store).respond("I am interested in pottery")
        reopened = VisitorInterestStore(db_path)
        interests = reopened.get_interests(visitor)
        other_interests = reopened.get_interests(other_visitor)
        checks.append(report("Persistence and isolation", "Two interests survive reopening; the second visitor has only pottery",
                             f"save replies={save_one!r}, {save_two!r}, {other_reply!r}; "
                             f"reopened={interests}; other={other_interests}",
                             interests == ["bronze sculptures", "Indian textiles"]
                             and other_interests == ["pottery"]
                             and all("Saved interests:" in reply for reply in (save_one, save_two, other_reply))))

        duplicate_reply = conversation.respond("I am interested in bronze sculptures")
        after_duplicate = reopened.get_interests(visitor)
        checks.append(report("Duplicate prevention", "One row per repeated visitor interest",
                             f"reply={duplicate_reply!r}; stored={after_duplicate}",
                             after_duplicate.count("bronze sculptures") == 1 and len(after_duplicate) == 2))

        try:
            reply = conversation.respond("Recommend exhibits for me")
            exhibits = conversation.last_recommendations
            ids = [item["exhibit_id"] for item in exhibits]
            valid = (len(exhibits) == 5 and len(ids) == len(set(ids))
                     and all(item_id in CATALOGUE and item_id in reply for item_id in ids)
                     and all(item.get("explanation") for item in exhibits))
            checks.append(report("Personalized recommendations", "Five unique catalogue exhibits with explanations",
                                 f"IDs={ids}; reply={reply!r}", valid))
        except Exception as error:
            checks.append(report("Personalized recommendations", "Five explained exhibits",
                                 f"{type(error).__name__}: {error}", False))

    print(f"\nPassed: {sum(checks)}/{len(checks)}")
    return 0 if all(checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())

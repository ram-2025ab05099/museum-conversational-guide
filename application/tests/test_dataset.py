"""Check the generated JSON inventory against its PDF catalogue."""

import json
import sys
from pathlib import Path


APP_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP_DIR))

from build_index import EXHIBITS_PATH, extract_chunks  # noqa: E402


REQUIRED_FIELDS = (
    "exhibit_id", "name", "gallery", "period", "category",
    "material", "description", "topics", "source_reference",
)


def report(label, expected, observed, passed):
    print(f"{label}: {'PASS' if passed else 'FAIL'}")
    print(f"  Expected: {expected}")
    print(f"  Observed: {observed}")
    return passed


def main():
    try:
        exhibits = json.loads(EXHIBITS_PATH.read_text(encoding="utf-8"))
        ids = [item.get("exhibit_id") for item in exhibits]
        checks = [
            report("Record count", "100 exhibit records", f"{len(exhibits)} records", len(exhibits) == 100),
            report("Unique IDs", "100 distinct, nonempty IDs", f"{len(set(ids))} distinct IDs",
                   len(ids) == len(set(ids)) and all(ids)),
        ]
        missing = [
            f"record {number}: {field}"
            for number, item in enumerate(exhibits, 1)
            for field in REQUIRED_FIELDS
            if field not in item or not item[field]
        ]
        invalid_topics = [item.get("exhibit_id") for item in exhibits
                          if not isinstance(item.get("topics"), list)
                          or not all(isinstance(topic, str) and topic.strip() for topic in item["topics"])]
        checks.append(report("Mandatory fields", "All required fields populated; topics is a list of strings",
                             f"{len(missing)} missing fields; {len(invalid_topics)} invalid topics lists",
                             not missing and not invalid_topics))
        if missing:
            print("  Missing:", ", ".join(missing[:10]))
        chunks = extract_chunks()
        json_ids, pdf_ids = set(ids), set(chunks)
        checks.append(report("JSON/PDF IDs", "Identical sets of 100 exhibit IDs",
                             f"JSON={len(json_ids)}, PDF={len(pdf_ids)}, "
                             f"JSON-only={sorted(json_ids - pdf_ids)}, PDF-only={sorted(pdf_ids - json_ids)}",
                             json_ids == pdf_ids and len(pdf_ids) == 100))
        return 0 if all(checks) else 1
    except Exception as error:
        report("Dataset validation", "Readable JSON and PDF catalogue", f"{type(error).__name__}: {error}", False)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

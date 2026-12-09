"""Build a deterministic 100-object catalogue from The Met Open Access CSV."""

import csv
import json
from collections import Counter
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, KeepTogether
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.styles import ParagraphStyle
from xml.sax.saxutils import escape


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "museum_data" / "MetObjects.csv"
OUTPUT = Path(__file__).resolve().parent / "datasets"
QUOTAS = {
    "Sculpture": 20,
    "Paintings and Manuscripts": 20,
    "Textiles and Dress": 20,
    "Jewelry and Decorative Arts": 20,
    "Arms and Armor": 10,
    "Musical Instruments": 10,
}


def clean(value):
    return " ".join((value or "").replace("\ufffd", "-").split())


def gallery_for(row):
    kind = clean(row["Classification"]).lower()
    department = clean(row["Department"]).lower()
    if department == "musical instruments":
        return "Musical Instruments"
    if any(word in kind for word in ("dagger", "sword", "shield", "weapon", "armor", "helmet", "knife", "firearm", "archery", "mail")):
        return "Arms and Armor"
    if any(word in kind for word in ("textile", "dress", "costume", "rug")):
        return "Textiles and Dress"
    if any(word in kind for word in ("codice", "painting", "print", "drawing", "manuscript")):
        return "Paintings and Manuscripts"
    if any(word in kind for word in ("sculpture", "stone", "terracotta")):
        return "Sculpture"
    if any(word in kind for word in ("jewelry", "metal", "jade", "glass", "ivor", "wood", "coin", "chess", "hardstone")):
        return "Jewelry and Decorative Arts"
    return None


def eligible(row):
    origin = clean(row["Country"]).casefold() == "india" or clean(row["Culture"]).casefold() in {"india", "indian"}
    return (origin and row["Is Public Domain"] == "True"
            and all(clean(row[k]) for k in ("Object ID", "Object Date", "Medium", "Link Resource"))
            and (clean(row["Title"]) or clean(row["Object Name"])))


def build_record(row, gallery):
    name = clean(row["Title"]) or clean(row["Object Name"])
    category = clean(row["Classification"]) or clean(row["Object Name"])
    period = clean(row["Object Date"])
    material = clean(row["Medium"])
    parts = [f"{name} is catalogued by The Metropolitan Museum of Art as {category.lower()}.",
             f"The recorded date is {period}; the recorded medium is {material}."]
    for field, label in (("Culture", "Culture"), ("Region", "Region"), ("Dynasty", "Dynasty")):
        if clean(row[field]):
            parts.append(f"{label}: {clean(row[field])}.")
    topics = list(dict.fromkeys([gallery.lower(), category.lower(), material.lower(), period.lower()]))
    return {
        "exhibit_id": f"MET-{clean(row['Object ID'])}",
        "name": name,
        "gallery": gallery,
        "period": period,
        "category": category,
        "material": material,
        "description": " ".join(parts),
        "topics": topics,
        "source_reference": clean(row["Link Resource"]),
    }


def select_records():
    buckets = {gallery: [] for gallery in QUOTAS}
    with SOURCE.open(encoding="utf-8-sig", errors="replace", newline="") as stream:
        for row in csv.DictReader(stream):
            if eligible(row):
                gallery = gallery_for(row)
                if gallery:
                    buckets[gallery].append(row)
    records = []
    for gallery, quota in QUOTAS.items():
        # Prefer informative titles and varied classifications; break ties by Object ID.
        candidates = sorted(buckets[gallery], key=lambda r: (not bool(clean(r["Title"])), int(r["Object ID"])))
        by_category = {}
        for row in candidates:
            by_category.setdefault(clean(row["Classification"]) or clean(row["Object Name"]), []).append(row)
        chosen = []
        while len(chosen) < quota and any(by_category.values()):
            for category in sorted(by_category):
                if by_category[category] and len(chosen) < quota:
                    chosen.append(by_category[category].pop(0))
        if len(chosen) != quota:
            raise ValueError(f"Only {len(chosen)} eligible objects for {gallery}; need {quota}")
        records.extend(build_record(row, gallery) for row in chosen)
    return records


def write_pdf(records, path):
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="CatalogueTitle", parent=styles["Title"], alignment=TA_CENTER, spaceAfter=16))
    styles.add(ParagraphStyle(name="ExhibitHeading", parent=styles["Heading3"], textColor=colors.HexColor("#17365D"), spaceBefore=10))
    styles.add(ParagraphStyle(name="ExhibitBody", parent=styles["BodyText"], leading=13, spaceAfter=4))
    story = [Paragraph("Museum Exhibit Catalogue", styles["CatalogueTitle"]),
             Paragraph("100 Indian heritage objects from The Metropolitan Museum of Art Open Access data. Gallery assignments are synthetic; descriptions restate source metadata.", styles["BodyText"]), Spacer(1, 12)]
    for item in records:
        lines = [Paragraph(escape(item["exhibit_id"] + " — " + item["name"]), styles["ExhibitHeading"])]
        for label, value in (("Gallery", item["gallery"]), ("Period", item["period"]), ("Category", item["category"]), ("Material", item["material"]), ("Description", item["description"]), ("Topics", ", ".join(item["topics"])), ("Original source", item["source_reference"])):
            lines.append(Paragraph(f"<b>{label}:</b> {escape(value)}", styles["ExhibitBody"]))
        story.append(KeepTogether(lines))
    path.parent.mkdir(parents=True, exist_ok=True)
    SimpleDocTemplate(str(path), pagesize=(595.28, 841.89), rightMargin=48, leftMargin=48, topMargin=48, bottomMargin=48, title="Museum Exhibit Catalogue", author="Group 77").build(story)


def main():
    records = select_records()
    OUTPUT.mkdir(parents=True, exist_ok=True)
    json_path = OUTPUT / "exhibits.json"
    pdf_path = OUTPUT / "pdf" / "museum_exhibit_catalogue.pdf"
    json_path.write_text(json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    write_pdf(records, pdf_path)
    print(f"Artifacts: {len(records)}")
    for gallery, count in Counter(record["gallery"] for record in records).items():
        print(f"  {gallery}: {count}")
    print(f"JSON: {json_path}")
    print(f"PDF: {pdf_path}")


if __name__ == "__main__":
    main()

"""Urdu screen labels (BR-18; PRD Part 4 §4.4 rule 3), keyed by the field name after the screen.

Only words the PRD's own glossary (Part 19) gives. A field without one keeps its English label.
"""

URDU_LABELS = {
    "tana_count": "تانا کاؤنٹ",
    "bana_count": "بانا کاؤنٹ",
    "ends": "اینڈز",
    "epi": "فی انچ اینڈز",
    "ppi": "فی انچ پک",
    "reed": "ریڈ",
    "crimp": "کرمپ",
    "width": "پنا",
    "lot_no": "لاٹ",
    "beam_no": "بیم",
    "bags": "بوری",
}


def localized(key: str, english: str, language: str) -> str:
    """The label for a user whose language is `language`. Safe to apply twice."""
    urdu = URDU_LABELS.get(key.rsplit(".", 1)[-1])
    if language == "en" or urdu is None or urdu in english:
        return english
    return urdu if language == "ur" else f"{english} · {urdu}"

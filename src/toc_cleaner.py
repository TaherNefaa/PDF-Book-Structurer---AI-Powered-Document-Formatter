#toc_cleaner.py
import re


SPECIAL_TITLES = {
    "introduction",
    "conclusion",
    "bibliographie",
    "annexe",
    "annexes",
    "résumé",
    "resume",
    "remerciements",
    "préface",
    "preface",
    "avant-propos",
    "avant propos",
    "prologue",
    "épilogue",
    "epilogue"
}


def normalize_spaces(line):
    return re.sub(r"\s+", " ", line).strip()


def remove_page_number_and_dots(line):
    line = re.sub(r"\s*\.{2,}\s*\d+\s*$", "", line)
    line = re.sub(r"\s+\d+\s*$", "", line)
    return line.strip()


def detect_chapter_line(line):
    match = re.match(r"^(chapitre|chapter)\s+([ivxlcdm\d]+)\s*[:\-]?\s*(.*)$", line, re.IGNORECASE)
    if not match:
        return None

    title = match.group(3).strip()
    if not title:
        title = f"{match.group(1)} {match.group(2)}"

    return {
        "level": 1,
        "kind": "chapter",
        "title": title
    }


def detect_decimal_numbering(line):
    match = re.match(r"^(\d+(?:\.\d+)+)\s+(.*)$", line)
    if not match:
        return None

    numbering = match.group(1)
    title = match.group(2).strip()
    level = numbering.count(".") + 1

    if level == 2:
        kind = "section"
    else:
        kind = "subsection"

    return {
        "level": level,
        "kind": kind,
        "title": title
    }


def detect_simple_numbering(line):
    match = re.match(r"^(\d+)[\./)]\s*(.*)$", line)
    if not match:
        return None

    title = match.group(2).strip()
    return {
        "level": 3,
        "kind": "subsection",
        "title": title
    }


def detect_letter_numbering(line):
    match = re.match(r"^([a-zA-Z])[\)\.]?\s+(.*)$", line)
    if not match:
        return None

    title = match.group(2).strip()
    return {
        "level": 4,
        "kind": "subsection",
        "title": title
    }


def detect_special_title(line):
    lowered = line.lower().strip(" :.-")
    if lowered in SPECIAL_TITLES:
        return {
            "level": 1,
            "kind": "special",
            "title": line.strip()
        }
    return None


def should_skip_line(line):
    lowered = line.lower().strip()
    return lowered in {
        "sommaire",
        "table des matières",
        "table des matieres",
        "contents"
    }


def clean_toc_line(line):
    raw = line
    line = normalize_spaces(line)
    line = remove_page_number_and_dots(line)
    line = normalize_spaces(line)

    if not line:
        return None

    if should_skip_line(line):
        return None

    special = detect_special_title(line)
    if special:
        return {"raw": raw, **special}

    chapter = detect_chapter_line(line)
    if chapter:
        return {"raw": raw, **chapter}

    decimal = detect_decimal_numbering(line)
    if decimal:
        return {"raw": raw, **decimal}

    simple = detect_simple_numbering(line)
    if simple:
        return {"raw": raw, **simple}

    letter = detect_letter_numbering(line)
    if letter:
        return {"raw": raw, **letter}

    return {
        "raw": raw,
        "level": 1,
        "kind": "unknown",
        "title": line
    }


def clean_toc_lines(lines):
    cleaned = []

    for line in lines:
        item = clean_toc_line(line)
        if item is not None:
            cleaned.append(item)

    return cleaned
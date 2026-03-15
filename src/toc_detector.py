#toc_detector.py
def is_toc_like_page(page_text):
    lines = [line.strip() for line in page_text.splitlines() if line.strip()]

    if not lines:
        return False

    toc_like_count = 0

    for line in lines:
        has_dots = "." in line and line.count(".") >= 3
        short_line = len(line) <= 120
        starts_with_number = False

        first_word = line.split()[0] if line.split() else ""

        if first_word:
            if first_word[0].isdigit():
                starts_with_number = True
            elif first_word.upper() in ["I", "II", "III", "IV", "V", "A", "B", "C", "D"]:
                starts_with_number = True

        if short_line and (has_dots or starts_with_number):
            toc_like_count += 1

    return toc_like_count >= 3


def detect_toc_pages(pages, max_pages_to_scan=15):
    keywords = ["sommaire", "table des matières", "table des matieres", "contents"]
    toc_pages = []

    limit = min(max_pages_to_scan, len(pages))
    start_index = -1

    for i in range(limit):
        page_text = pages[i]["text"].lower()
        for keyword in keywords:
            if keyword in page_text:
                start_index = i
                break
        if start_index != -1:
            break

    if start_index == -1:
        return []

    toc_pages.append(pages[start_index])

    for i in range(start_index + 1, limit):
        page_text = pages[i]["text"]
        if is_toc_like_page(page_text):
            toc_pages.append(pages[i])
        else:
            break

    return toc_pages
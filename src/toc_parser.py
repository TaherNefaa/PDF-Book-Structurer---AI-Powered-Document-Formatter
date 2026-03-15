#toc_parser.py
def extract_toc_lines(toc_page_text):
    lines = toc_page_text.splitlines()
    clean_lines = []

    for line in lines:
        stripped = line.strip()

        if stripped:
            clean_lines.append(stripped)

    return clean_lines
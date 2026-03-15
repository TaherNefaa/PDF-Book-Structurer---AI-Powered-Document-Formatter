#toc_selector.py
from toc_detector import detect_toc_pages


def get_candidate_toc_pages(pages, config):
    if config.toc_start_page is not None and config.toc_end_page is not None:
        start_idx = config.toc_start_page - 1
        end_idx = config.toc_end_page - 1
        return pages[start_idx:end_idx + 1]

    if config.toc_start_page is not None:
        start_idx = config.toc_start_page - 1
        end_idx = start_idx + config.toc_extra_pages_after_start
        return pages[start_idx:end_idx + 1]

    detected = detect_toc_pages(pages, max_pages_to_scan=15)

    if not detected:
        return []

    return detected[:config.toc_candidate_pages]
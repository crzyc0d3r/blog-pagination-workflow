"""Fixed-size pages over records in stable publication order."""

import re
from urllib.parse import parse_qsl

PAGE_SIZE = 10


def parse_page(query):
    if not query:
        return 1
    [(key, value)] = parse_qsl(
        query, keep_blank_values=True, strict_parsing=True, errors="strict", max_num_fields=1
    )
    if key != "page" or not re.fullmatch(r"[1-9][0-9]{0,8}", value):
        raise ValueError("Invalid page")
    return int(value)


def get_posts(posts, query):
    try:
        page = parse_page(query)
    except ValueError:
        return 400, {"error": "Expected a single page number from 1 to 999999999 without leading zeroes."}

    start = (page - 1) * PAGE_SIZE
    stop = start + PAGE_SIZE
    return 200, {
        "items": posts[start:stop],
        "page": page,
        "page_size": PAGE_SIZE,
        "total": len(posts),
        "next_page": page + 1 if stop < len(posts) else None,
    }

"""
Kindle My Clippings.txt parser.

The file format is:
==========
Book Title (Author Name)
- Your Highlight on page 18 | Location 246-248 | Added on Sunday, January 5, 2020 8:45:28 AM

Highlight text here
==========
"""

import re
from datetime import datetime
from dataclasses import dataclass
from typing import List, Optional


@dataclass
class KindleHighlight:
    book_title: str
    author: str
    text: str
    page: Optional[int]
    location_start: Optional[int]
    location_end: Optional[int]
    added_on: Optional[datetime]


DATE_FORMATS = [
    "%A, %B %d, %Y %I:%M:%S %p",
    "%A, %d %B %Y %H:%M:%S",
    "%A, %B %d, %Y %H:%M:%S",
    "%d %B %Y %H:%M:%S",
]


def _parse_date(date_str: str) -> Optional[datetime]:
    date_str = date_str.strip()
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(date_str, fmt)
        except ValueError:
            continue
    return None


def _parse_title_author(line: str) -> tuple[str, str]:
    """Extract title and author from 'Title (Author)' line."""
    line = line.strip().lstrip("\ufeff").strip()
    # Match last parenthesised group as author
    match = re.match(r"^(.+?)\s*\(([^)]+)\)\s*$", line)
    if match:
        return match.group(1).strip(), match.group(2).strip()
    return line, "Unknown"


def parse_clippings(content: str) -> List[KindleHighlight]:
    """Parse a My Clippings.txt file and return a list of highlights."""
    highlights: List[KindleHighlight] = []

    # Entries are separated by a line of "=========="
    entries = content.split("==========")

    for entry in entries:
        entry = entry.strip()
        if not entry:
            continue

        lines = [l for l in entry.splitlines()]
        if len(lines) < 2:
            continue

        # Line 0: "Book Title (Author)"
        book_title, author = _parse_title_author(lines[0])

        # Line 1: "- Your Highlight on page X | Location X-X | Added on ..."
        meta_line = lines[1].strip() if len(lines) > 1 else ""

        # Skip bookmarks and notes — only process highlights
        if "Bookmark" in meta_line or "- Your Note" in meta_line:
            continue

        page: Optional[int] = None
        page_match = re.search(r"page (\d+)", meta_line, re.IGNORECASE)
        if page_match:
            page = int(page_match.group(1))

        location_start: Optional[int] = None
        location_end: Optional[int] = None
        loc_match = re.search(r"[Ll]ocation (\d+)(?:-(\d+))?", meta_line)
        if loc_match:
            location_start = int(loc_match.group(1))
            if loc_match.group(2):
                location_end = int(loc_match.group(2))

        added_on: Optional[datetime] = None
        date_match = re.search(r"Added on (.+)$", meta_line)
        if date_match:
            added_on = _parse_date(date_match.group(1))

        # Lines 2+ are the highlight text (skip blank separator line)
        text_lines = lines[2:]
        text = "\n".join(text_lines).strip()

        if not text:
            continue

        highlights.append(
            KindleHighlight(
                book_title=book_title,
                author=author,
                text=text,
                page=page,
                location_start=location_start,
                location_end=location_end,
                added_on=added_on,
            )
        )

    return highlights

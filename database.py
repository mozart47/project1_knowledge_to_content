"""
SQLite database layer for Kindle Highlights.
"""

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from typing import List, Optional

DB_PATH = "kindle_highlights.db"


@contextmanager
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


def init_db():
    with get_db() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS books (
                id      INTEGER PRIMARY KEY AUTOINCREMENT,
                title   TEXT NOT NULL,
                author  TEXT NOT NULL,
                UNIQUE(title, author)
            );

            CREATE TABLE IF NOT EXISTS highlights (
                id             INTEGER PRIMARY KEY AUTOINCREMENT,
                book_id        INTEGER NOT NULL,
                text           TEXT    NOT NULL,
                page           INTEGER,
                location_start INTEGER,
                location_end   INTEGER,
                added_on       TEXT,
                FOREIGN KEY (book_id) REFERENCES books(id)
            );

            CREATE TABLE IF NOT EXISTS generated_content (
                id                 INTEGER PRIMARY KEY AUTOINCREMENT,
                highlight_ids      TEXT NOT NULL,
                original_caption   TEXT,
                translated_caption TEXT,
                hashtags           TEXT,
                card_style         TEXT DEFAULT 'gradient',
                created_at         TEXT NOT NULL
            );
            """
        )
        conn.commit()


# ---------------------------------------------------------------------------
# Books
# ---------------------------------------------------------------------------

def upsert_book(title: str, author: str) -> int:
    with get_db() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO books (title, author) VALUES (?, ?)",
            (title, author),
        )
        conn.commit()
        row = conn.execute(
            "SELECT id FROM books WHERE title = ? AND author = ?", (title, author)
        ).fetchone()
        return row["id"]


def get_books() -> List[dict]:
    with get_db() as conn:
        rows = conn.execute(
            """
            SELECT b.id, b.title, b.author, COUNT(h.id) AS highlight_count
            FROM books b
            LEFT JOIN highlights h ON b.id = h.book_id
            GROUP BY b.id
            ORDER BY b.title COLLATE NOCASE
            """
        ).fetchall()
        return [dict(r) for r in rows]


# ---------------------------------------------------------------------------
# Highlights
# ---------------------------------------------------------------------------

def insert_highlight(
    book_id: int,
    text: str,
    page: Optional[int],
    location_start: Optional[int],
    location_end: Optional[int],
    added_on: Optional[datetime],
) -> int:
    with get_db() as conn:
        existing = conn.execute(
            "SELECT id FROM highlights WHERE book_id = ? AND text = ?",
            (book_id, text),
        ).fetchone()
        if existing:
            return existing["id"]

        added_on_str = added_on.isoformat() if added_on else None
        cursor = conn.execute(
            """
            INSERT INTO highlights (book_id, text, page, location_start, location_end, added_on)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (book_id, text, page, location_start, location_end, added_on_str),
        )
        conn.commit()
        return cursor.lastrowid


def get_highlights(
    book_id: Optional[int] = None, search: Optional[str] = None
) -> List[dict]:
    with get_db() as conn:
        query = """
            SELECT h.id, h.text, h.page, h.location_start, h.location_end, h.added_on,
                   b.title AS book_title, b.author, b.id AS book_id
            FROM highlights h
            JOIN books b ON h.book_id = b.id
        """
        params: list = []
        conditions: list = []

        if book_id is not None:
            conditions.append("h.book_id = ?")
            params.append(book_id)

        if search:
            conditions.append("(h.text LIKE ? OR b.title LIKE ? OR b.author LIKE ?)")
            term = f"%{search}%"
            params.extend([term, term, term])

        if conditions:
            query += " WHERE " + " AND ".join(conditions)

        query += " ORDER BY b.title COLLATE NOCASE, COALESCE(h.location_start, h.id)"
        rows = conn.execute(query, params).fetchall()
        return [dict(r) for r in rows]


def get_highlights_by_ids(ids: List[int]) -> List[dict]:
    if not ids:
        return []
    with get_db() as conn:
        placeholders = ",".join("?" * len(ids))
        rows = conn.execute(
            f"""
            SELECT h.id, h.text, h.page, h.location_start, h.location_end, h.added_on,
                   b.title AS book_title, b.author
            FROM highlights h
            JOIN books b ON h.book_id = b.id
            WHERE h.id IN ({placeholders})
            """,
            ids,
        ).fetchall()
        return [dict(r) for r in rows]


# ---------------------------------------------------------------------------
# Generated content
# ---------------------------------------------------------------------------

def save_generated_content(
    highlight_ids: List[int],
    original_caption: str,
    translated_caption: Optional[str],
    hashtags: str,
    card_style: str = "gradient",
) -> int:
    with get_db() as conn:
        cursor = conn.execute(
            """
            INSERT INTO generated_content
                (highlight_ids, original_caption, translated_caption, hashtags, card_style, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                json.dumps(highlight_ids),
                original_caption,
                translated_caption,
                hashtags,
                card_style,
                datetime.now().isoformat(),
            ),
        )
        conn.commit()
        return cursor.lastrowid


def get_generated_content() -> List[dict]:
    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM generated_content ORDER BY created_at DESC"
        ).fetchall()
        result = []
        for r in rows:
            item = dict(r)
            item["highlight_ids"] = json.loads(item["highlight_ids"])
            result.append(item)
        return result


def delete_generated_content(content_id: int) -> bool:
    with get_db() as conn:
        cursor = conn.execute(
            "DELETE FROM generated_content WHERE id = ?", (content_id,)
        )
        conn.commit()
        return cursor.rowcount > 0

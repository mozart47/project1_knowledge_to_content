"""
Kindle Highlights → Instagram Content Generator
FastAPI backend
"""

import os
from typing import List, Optional

from dotenv import load_dotenv
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

load_dotenv()

from ai_service import generate_instagram_content, translate_to_spanish
from database import (
    delete_generated_content,
    get_books,
    get_generated_content,
    get_highlights,
    get_highlights_by_ids,
    init_db,
    insert_highlight,
    save_generated_content,
    upsert_book,
)
from parser import parse_clippings

app = FastAPI(title="Kindle Highlights → Instagram")

init_db()

# ---------------------------------------------------------------------------
# Static files / SPA
# ---------------------------------------------------------------------------

app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/", include_in_schema=False)
def root():
    return FileResponse("static/index.html")


# ---------------------------------------------------------------------------
# Upload
# ---------------------------------------------------------------------------


@app.post("/api/upload")
async def upload_clippings(file: UploadFile = File(...)):
    raw = await file.read()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("latin-1")

    highlights = parse_clippings(text)

    imported = 0
    skipped = 0
    for h in highlights:
        book_id = upsert_book(h.book_title, h.author)
        highlight_id = insert_highlight(
            book_id=book_id,
            text=h.text,
            page=h.page,
            location_start=h.location_start,
            location_end=h.location_end,
            added_on=h.added_on,
        )
        # insert_highlight returns existing id on duplicate
        if highlight_id:
            imported += 1
        else:
            skipped += 1

    return {
        "message": f"Imported {imported} highlights ({skipped} duplicates skipped)",
        "imported": imported,
        "total_parsed": len(highlights),
    }


# ---------------------------------------------------------------------------
# Books & Highlights
# ---------------------------------------------------------------------------


@app.get("/api/books")
def list_books():
    return get_books()


@app.get("/api/highlights")
def list_highlights(
    book_id: Optional[int] = None, search: Optional[str] = None
):
    return get_highlights(book_id=book_id, search=search)


# ---------------------------------------------------------------------------
# Content Generation
# ---------------------------------------------------------------------------


class GenerateRequest(BaseModel):
    highlight_ids: List[int]
    tone: str = "inspirational"
    translate: bool = False
    card_style: str = "gradient"


@app.post("/api/generate")
def generate(req: GenerateRequest):
    highlights = get_highlights_by_ids(req.highlight_ids)
    if not highlights:
        raise HTTPException(status_code=404, detail="No highlights found for the given IDs")

    try:
        result = generate_instagram_content(highlights, tone=req.tone)
    except ValueError as exc:
        raise HTTPException(status_code=500, detail=str(exc))

    translated_caption: Optional[str] = None
    translated_hashtags: Optional[str] = None

    if req.translate:
        try:
            tr = translate_to_spanish(result["caption"], result["hashtags"])
            translated_caption = tr["caption"]
            translated_hashtags = tr["hashtags"]
        except ValueError as exc:
            raise HTTPException(status_code=500, detail=str(exc))

    content_id = save_generated_content(
        highlight_ids=req.highlight_ids,
        original_caption=result["caption"],
        translated_caption=translated_caption,
        hashtags=result["hashtags"],
        card_style=req.card_style,
    )

    return {
        "id": content_id,
        "caption": result["caption"],
        "hashtags": result["hashtags"],
        "translated_caption": translated_caption,
        "translated_hashtags": translated_hashtags,
        "highlights": highlights,
    }


class TranslateRequest(BaseModel):
    caption: str
    hashtags: str = ""


@app.post("/api/translate")
def translate(req: TranslateRequest):
    try:
        result = translate_to_spanish(req.caption, req.hashtags)
        return result
    except ValueError as exc:
        raise HTTPException(status_code=500, detail=str(exc))


# ---------------------------------------------------------------------------
# History
# ---------------------------------------------------------------------------


@app.get("/api/history")
def history():
    return get_generated_content()


@app.delete("/api/history/{content_id}")
def delete_history_item(content_id: int):
    ok = delete_generated_content(content_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Content not found")
    return {"deleted": content_id}

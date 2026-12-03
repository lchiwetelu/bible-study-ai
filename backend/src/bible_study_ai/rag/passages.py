
from sqlalchemy import select
from sqlalchemy.orm import Session

from bible_study_ai.models.book import Book
from bible_study_ai.models.chapter import Chapter
from bible_study_ai.models.translation import Translation
from bible_study_ai.models.verse import Verse
from bible_study_ai.rag.reference_normalizer import normalize_reference


DEFAULT_TRANSLATION = "WEB"


def parse_reference(reference: str) -> dict:
    """Parse a canonical Bible reference into its component parts."""

    import re

    pattern = re.compile(
        r"^\s*(?P<book>.+?)\s+"
        r"(?P<chapter>\d+):"
        r"(?P<start>\d+)"
        r"(?:\s*-\s*(?P<end>\d+))?\s*$"
    )

    match = pattern.fullmatch(reference)

    if not match:
        raise ValueError(f"Invalid Bible reference: {reference}")

    parts = match.groupdict()

    book = parts["book"].strip()
    chapter = int(parts["chapter"])
    start_verse = int(parts["start"])
    end_verse = int(parts["end"]) if parts["end"] else start_verse

    if chapter < 1 or start_verse < 1:
        raise ValueError("Chapter and verse numbers must be positive.")

    if end_verse < start_verse:
        raise ValueError("End verse cannot be before start verse.")

    return {
        "book": book,
        "chapter": chapter,
        "start_verse": start_verse,
        "end_verse": end_verse,
    }


def fetch_passage(
    session: Session,
    book_name: str,
    chapter_number: int,
    start_verse: int,
    end_verse: int | None = None,
) -> dict | None:
    """Fetch a Bible passage from PostgreSQL."""

    end_verse = end_verse if end_verse is not None else start_verse

    if chapter_number < 1 or start_verse < 1 or end_verse < start_verse:
        raise ValueError("Invalid chapter or verse range.")

    statement = (
        select(
            Translation.code.label("translation_code"),
            Book.name.label("book_name"),
            Chapter.number.label("chapter_number"),
            Verse.number.label("verse_number"),
            Verse.text.label("verse_text"),
        )
        .join(Book, Book.translation_id == Translation.id)
        .join(Chapter, Chapter.book_id == Book.id)
        .join(Verse, Verse.chapter_id == Chapter.id)
        .where(
            Translation.code == DEFAULT_TRANSLATION,
            Book.name.ilike(book_name),
            Chapter.number == chapter_number,
        )
    )

    rows = session.execute(statement).all()

    selected_verses = sorted(
        [
            row
            for row in rows
            if start_verse <= int(row.verse_number) <= end_verse
        ],
        key=lambda row: int(row.verse_number),
    )

    if not selected_verses:
        return None

    return {
        "translation": selected_verses[0].translation_code,
        "book": selected_verses[0].book_name,
        "chapter": selected_verses[0].chapter_number,
        "verses": [
            {
                "number": row.verse_number,
                "text": row.verse_text,
            }
            for row in selected_verses
        ],
    }


def fetch_passage_by_reference(
    session: Session,
    reference: str,
) -> dict | None:
    """Fetch a passage using a canonical Bible reference."""

    parsed = parse_reference(reference)

    return fetch_passage(
        session=session,
        book_name=parsed["book"],
        chapter_number=parsed["chapter"],
        start_verse=parsed["start_verse"],
        end_verse=parsed["end_verse"],
    )


def fetch_passage_from_query(
    session: Session,
    query: str,
) -> dict:
    """Normalize a natural-language query and fetch its Bible passage."""

    reference = normalize_reference(query)

    if reference is None:
        return {
            "status": "no_reference",
            "reference": None,
            "passage": None,
        }

    passage = fetch_passage_by_reference(
        session=session,
        reference=reference,
    )

    if passage is None:
        return {
            "status": "not_found",
            "reference": reference,
            "passage": None,
        }

    return {
        "status": "success",
        "reference": reference,
        "passage": passage,
    }

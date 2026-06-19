"""Shared book-import helpers for the API upload endpoint and the CLI importer."""

from __future__ import annotations

from io import BytesIO
from pathlib import Path
from typing import Any

import pandas as pd
from sqlalchemy.orm import Session

from .models import Book


COLUMN_ALIASES = {
    "isbn": "isbn",
    "book-isbn": "isbn",
    "book isbn": "isbn",
    "book_isbn": "isbn",
    "title": "title",
    "book-title": "title",
    "book title": "title",
    "book_title": "title",
    "name": "title",
    "author": "author",
    "book-author": "author",
    "book author": "author",
    "book_author": "author",
    "publisher": "publisher",
    "publication year": "publication_year",
    "publication-year": "publication_year",
    "publication_year": "publication_year",
    "year-of-publication": "publication_year",
    "year of publication": "publication_year",
    "year": "publication_year",
    "total copies": "total_copies",
    "total-copies": "total_copies",
    "total_copies": "total_copies",
    "copies": "total_copies",
    "copy": "total_copies",
    "quantity": "total_copies",
    "stock": "total_copies",
}


def _normalise_header(header: Any) -> str:
    text = str(header).strip().replace("_", " ").lower()
    text = " ".join(text.split())
    return text


def clean_text(value: Any) -> str | None:
    if pd.isna(value):
        return None
    text = str(value).strip()
    if text.lower() in {"nan", "none", "null", ""}:
        return None
    return " ".join(text.split())


def clean_isbn(value: Any) -> str | None:
    text = clean_text(value)
    if not text:
        return None
    return text.replace(" ", "").replace("\u200b", "")[:40]


def clean_year(value: Any) -> int | None:
    try:
        text = str(value).strip()
        if not text or text.lower() in {"nan", "none", "null"}:
            return None
        year = int(float(text))
        if 0 < year <= 2100:
            return year
    except Exception:
        return None
    return None


def clean_copies(value: Any, default: int = 1) -> int:
    try:
        text = str(value).strip()
        if not text or text.lower() in {"nan", "none", "null"}:
            return default
        copies = int(float(text))
        return max(copies, 1)
    except Exception:
        return default


def read_books_dataframe_from_bytes(filename: str, data: bytes) -> pd.DataFrame:
    """Read CSV or Excel bytes into a DataFrame using forgiving settings."""
    suffix = Path(filename).suffix.lower()

    if suffix in {".xlsx", ".xls"}:
        return pd.read_excel(BytesIO(data), dtype=str)

    encodings = ["utf-8", "utf-8-sig", "latin-1", "ISO-8859-1"]
    separators = [",", ";", "\t"]
    last_error: Exception | None = None

    for encoding in encodings:
        for sep in separators:
            try:
                df = pd.read_csv(
                    BytesIO(data),
                    sep=sep,
                    encoding=encoding,
                    quotechar='"',
                    escapechar="\\",
                    on_bad_lines="skip",
                    dtype=str,
                    low_memory=False,
                )
                normalised_columns = {_normalise_header(col): col for col in df.columns}
                if any(alias in normalised_columns for alias in COLUMN_ALIASES):
                    return df
            except Exception as exc:
                last_error = exc

    raise ValueError(f"Could not read the uploaded file as CSV or Excel. Last error: {last_error}")


def read_books_dataframe_from_path(path: str | Path) -> pd.DataFrame:
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")
    return read_books_dataframe_from_bytes(path.name, path.read_bytes())


def normalise_books_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    rename_map: dict[str, str] = {}
    used_targets: set[str] = set()

    for column in df.columns:
        key = _normalise_header(column)
        target = COLUMN_ALIASES.get(key)
        if target and target not in used_targets:
            rename_map[column] = target
            used_targets.add(target)

    df = df.rename(columns=rename_map)

    required = {"isbn", "title"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(
            "Missing required columns: "
            + ", ".join(sorted(missing))
            + ". Accepted examples are ISBN/Book-Title or isbn/title."
        )

    if "author" not in df.columns:
        df["author"] = None
    if "publisher" not in df.columns:
        df["publisher"] = None
    if "publication_year" not in df.columns:
        df["publication_year"] = None
    if "total_copies" not in df.columns:
        df["total_copies"] = 1

    df = df[["isbn", "title", "author", "publisher", "publication_year", "total_copies"]].copy()
    df["isbn"] = df["isbn"].apply(clean_isbn)
    df["title"] = df["title"].apply(clean_text)
    df["author"] = df["author"].apply(clean_text)
    df["publisher"] = df["publisher"].apply(clean_text)
    df["publication_year"] = df["publication_year"].apply(clean_year)
    df["total_copies"] = df["total_copies"].apply(clean_copies)

    before_clean = len(df)
    df = df.dropna(subset=["isbn", "title"])
    df = df.drop_duplicates(subset=["isbn"], keep="first")
    df.attrs["skipped_rows"] = before_clean - len(df)
    return df


def import_books_dataframe(df: pd.DataFrame, db: Session, commit_every: int = 5000) -> dict[str, int]:
    """Insert/update books in chunks so large Kaggle files import quickly."""
    clean_df = normalise_books_dataframe(df)
    inserted = 0
    updated = 0
    skipped = int(clean_df.attrs.get("skipped_rows", 0))
    records = clean_df.to_dict(orient="records")

    # Read existing ISBNs once instead of checking the database row-by-row.
    # This prevents the Kaggle dataset import from appearing stuck.
    existing_lookup = {
        isbn: (total_copies, available_copies)
        for isbn, total_copies, available_copies in db.query(
            Book.isbn, Book.total_copies, Book.available_copies
        ).all()
    }

    for start in range(0, len(records), commit_every):
        batch = records[start:start + commit_every]
        insert_mappings: list[dict[str, Any]] = []
        update_mappings: list[dict[str, Any]] = []

        for row in batch:
            total_copies = int(row.get("total_copies") or 1)
            existing = existing_lookup.get(row["isbn"])

            if existing:
                old_total, old_available = existing
                borrowed_count = max((old_total or 0) - (old_available or 0), 0)
                if total_copies < borrowed_count:
                    total_copies = borrowed_count
                update_mappings.append({
                    "isbn": row["isbn"],
                    "title": row["title"],
                    "author": row.get("author"),
                    "publisher": row.get("publisher"),
                    "publication_year": row.get("publication_year"),
                    "total_copies": total_copies,
                    "available_copies": max(total_copies - borrowed_count, 0),
                })
                existing_lookup[row["isbn"]] = (total_copies, max(total_copies - borrowed_count, 0))
                updated += 1
            else:
                insert_mappings.append({
                    "isbn": row["isbn"],
                    "title": row["title"],
                    "author": row.get("author"),
                    "publisher": row.get("publisher"),
                    "publication_year": row.get("publication_year"),
                    "total_copies": total_copies,
                    "available_copies": total_copies,
                })
                existing_lookup[row["isbn"]] = (total_copies, total_copies)
                inserted += 1

        if insert_mappings:
            db.bulk_insert_mappings(Book, insert_mappings)
        if update_mappings:
            db.bulk_update_mappings(Book, update_mappings)
        db.commit()

    return {
        "inserted": inserted,
        "updated": updated,
        "skipped": skipped,
        "clean_rows": len(clean_df),
    }

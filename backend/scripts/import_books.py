"""Import the Kaggle Books Dataset into the SQL database.

Supported files:
- CSV: .csv
- Excel: .xlsx or .xls

Supported columns include either Kaggle names:
- ISBN
- Book-Title
- Book-Author
- Year-Of-Publication
- Publisher

or simple names:
- isbn
- title
- author
- publication_year
- publisher
- total_copies

Usage:
    python scripts/import_books.py /data/raw/Books.csv
    python scripts/import_books.py /data/sample_books.csv
"""

import sys
from pathlib import Path

# Allow running from /app in Docker or from backend/ locally
sys.path.append(str(Path(__file__).resolve().parents[1]))

from app.database import Base, SessionLocal, engine  # noqa: E402
from app.import_utils import import_books_dataframe, read_books_dataframe_from_path  # noqa: E402


def import_books(file_path: str):
    Base.metadata.create_all(bind=engine)
    df = read_books_dataframe_from_path(file_path)
    db = SessionLocal()
    try:
        result = import_books_dataframe(df, db)
    finally:
        db.close()

    print(
        "Import completed. "
        f"Inserted: {result['inserted']}, "
        f"Updated: {result['updated']}, "
        f"Skipped: {result['skipped']}, "
        f"Clean rows: {result['clean_rows']}"
    )


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python scripts/import_books.py /path/to/Books.csv")
        sys.exit(1)
    import_books(sys.argv[1])

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from ..database import get_db
from ..dependencies import require_staff
from ..import_utils import import_books_dataframe, read_books_dataframe_from_bytes
from ..models import Book, BorrowTransaction, Reservation, User
from ..schemas import BookCreate, BookOut, BookUpdate

router = APIRouter(prefix="/books", tags=["Books"])


def book_to_out(book: Book) -> BookOut:
    status = "available" if book.available_copies > 0 else "unavailable"
    return BookOut(
        isbn=book.isbn,
        title=book.title,
        author=book.author,
        publisher=book.publisher,
        publication_year=book.publication_year,
        total_copies=book.total_copies,
        available_copies=book.available_copies,
        availability_status=status,
    )


@router.get("", response_model=list[BookOut])
def list_books(
    search: str | None = Query(default=None, description="Search title, ISBN, author, or publisher"),
    title: str | None = None,
    isbn: str | None = None,
    author: str | None = None,
    publisher: str | None = None,
    available: bool | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    query = db.query(Book)

    if search:
        like = f"%{search}%"
        query = query.filter(
            or_(Book.title.ilike(like), Book.isbn.ilike(like), Book.author.ilike(like), Book.publisher.ilike(like))
        )
    if title:
        query = query.filter(Book.title.ilike(f"%{title}%"))
    if isbn:
        query = query.filter(Book.isbn.ilike(f"%{isbn}%"))
    if author:
        query = query.filter(Book.author.ilike(f"%{author}%"))
    if publisher:
        query = query.filter(Book.publisher.ilike(f"%{publisher}%"))
    if available is True:
        query = query.filter(Book.available_copies > 0)
    if available is False:
        query = query.filter(Book.available_copies <= 0)

    books = query.order_by(Book.title.asc()).offset(offset).limit(limit).all()
    return [book_to_out(book) for book in books]


@router.post("/import")
async def import_books_upload(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff),
):
    filename = file.filename or "books.csv"
    if not filename.lower().endswith((".csv", ".xlsx", ".xls")):
        raise HTTPException(status_code=400, detail="Please upload a CSV or Excel file (.csv, .xlsx, .xls)")

    try:
        contents = await file.read()
        if not contents:
            raise HTTPException(status_code=400, detail="The uploaded file is empty")
        df = read_books_dataframe_from_bytes(filename, contents)
        result = import_books_dataframe(df, db)
    except HTTPException:
        raise
    except ValueError as exc:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Import failed: {exc}") from exc

    return {"message": "Books imported successfully", "filename": filename, **result}


@router.get("/{isbn}", response_model=BookOut)
def get_book(isbn: str, db: Session = Depends(get_db)):
    book = db.query(Book).filter(Book.isbn == isbn).first()
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    return book_to_out(book)


@router.post("", response_model=BookOut, status_code=201)
def add_book(payload: BookCreate, db: Session = Depends(get_db), current_user: User = Depends(require_staff)):
    isbn = payload.isbn.strip()
    existing = db.query(Book).filter(Book.isbn == isbn).first()
    if existing:
        raise HTTPException(status_code=400, detail="Book with this ISBN already exists")

    book = Book(
        isbn=isbn,
        title=payload.title.strip(),
        author=(payload.author or "").strip() or None,
        publisher=(payload.publisher or "").strip() or None,
        publication_year=payload.publication_year,
        total_copies=payload.total_copies,
        available_copies=payload.total_copies,
    )
    db.add(book)
    db.commit()
    db.refresh(book)
    return book_to_out(book)


@router.put("/{isbn}", response_model=BookOut)
def update_book(isbn: str, payload: BookUpdate, db: Session = Depends(get_db), current_user: User = Depends(require_staff)):
    book = db.query(Book).filter(Book.isbn == isbn).first()
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")

    data = payload.model_dump(exclude_unset=True)
    if "total_copies" in data and "available_copies" not in data:
        borrowed_count = max(book.total_copies - book.available_copies, 0)
        new_total = data["total_copies"]
        if new_total < borrowed_count:
            raise HTTPException(status_code=400, detail="Total copies cannot be less than currently borrowed copies")
        book.available_copies = new_total - borrowed_count

    for key, value in data.items():
        if key == "title" and value:
            value = value.strip()
        if key in {"author", "publisher"} and value is not None:
            value = value.strip() or None
        setattr(book, key, value)

    if book.available_copies > book.total_copies:
        raise HTTPException(status_code=400, detail="Available copies cannot be greater than total copies")

    db.commit()
    db.refresh(book)
    return book_to_out(book)


@router.delete("/{isbn}")
def delete_book(isbn: str, db: Session = Depends(get_db), current_user: User = Depends(require_staff)):
    book = db.query(Book).filter(Book.isbn == isbn).first()
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")

    active_borrow = db.query(BorrowTransaction).filter(
        BorrowTransaction.isbn == isbn,
        BorrowTransaction.status == "borrowed",
    ).first()
    if active_borrow:
        raise HTTPException(status_code=400, detail="Cannot delete a book that is currently borrowed")

    active_reservation = db.query(Reservation).filter(
        Reservation.isbn == isbn,
        Reservation.status == "active",
    ).first()
    if active_reservation:
        raise HTTPException(status_code=400, detail="Cannot delete a book with active reservations")

    try:
        db.delete(book)
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=400, detail="Cannot delete this book because it has transaction history") from exc

    return {"message": "Book deleted successfully"}

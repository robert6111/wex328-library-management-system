from datetime import datetime
from fastapi import APIRouter, Depends
from sqlalchemy import extract, func
from sqlalchemy.orm import Session
from ..database import get_db
from ..dependencies import require_staff
from ..models import Book, BorrowTransaction, User

router = APIRouter(prefix="/reports", tags=["Reports"])


@router.get("/most-borrowed")
def most_borrowed_books(db: Session = Depends(get_db), current_user: User = Depends(require_staff)):
    rows = db.query(
        Book.isbn,
        Book.title,
        func.count(BorrowTransaction.transaction_id).label("borrow_count"),
    ).join(BorrowTransaction, BorrowTransaction.isbn == Book.isbn).group_by(
        Book.isbn, Book.title
    ).order_by(func.count(BorrowTransaction.transaction_id).desc()).limit(10).all()

    return [{"isbn": r.isbn, "title": r.title, "borrow_count": r.borrow_count} for r in rows]


@router.get("/active-users")
def active_users(db: Session = Depends(get_db), current_user: User = Depends(require_staff)):
    rows = db.query(
        User.id,
        User.full_name,
        User.email,
        func.count(BorrowTransaction.transaction_id).label("transaction_count"),
    ).join(BorrowTransaction, BorrowTransaction.user_id == User.id).group_by(
        User.id, User.full_name, User.email
    ).order_by(func.count(BorrowTransaction.transaction_id).desc()).limit(10).all()

    return [
        {"user_id": r.id, "full_name": r.full_name, "email": r.email, "transaction_count": r.transaction_count}
        for r in rows
    ]


@router.get("/borrowed-books")
def currently_borrowed_books(db: Session = Depends(get_db), current_user: User = Depends(require_staff)):
    rows = db.query(BorrowTransaction, Book, User).join(Book, BorrowTransaction.isbn == Book.isbn).join(
        User, BorrowTransaction.user_id == User.id
    ).filter(BorrowTransaction.status == "borrowed").order_by(BorrowTransaction.borrow_date.desc()).all()

    return [
        {
            "transaction_id": t.transaction_id,
            "isbn": b.isbn,
            "title": b.title,
            "borrower": u.full_name,
            "borrow_date": t.borrow_date,
            "due_date": t.due_date,
            "status": t.status,
        }
        for t, b, u in rows
    ]


@router.get("/overdue-books")
def overdue_books(db: Session = Depends(get_db), current_user: User = Depends(require_staff)):
    now = datetime.utcnow()
    rows = db.query(BorrowTransaction, Book, User).join(Book, BorrowTransaction.isbn == Book.isbn).join(
        User, BorrowTransaction.user_id == User.id
    ).filter(
        BorrowTransaction.status == "borrowed",
        BorrowTransaction.due_date < now,
    ).order_by(BorrowTransaction.due_date.asc()).all()

    return [
        {
            "transaction_id": t.transaction_id,
            "isbn": b.isbn,
            "title": b.title,
            "borrower": u.full_name,
            "email": u.email,
            "due_date": t.due_date,
        }
        for t, b, u in rows
    ]


@router.get("/monthly-stats")
def monthly_borrowing_statistics(db: Session = Depends(get_db), current_user: User = Depends(require_staff)):
    rows = db.query(
        extract("year", BorrowTransaction.borrow_date).label("year"),
        extract("month", BorrowTransaction.borrow_date).label("month"),
        func.count(BorrowTransaction.transaction_id).label("borrow_count"),
    ).group_by("year", "month").order_by("year", "month").all()

    return [{"year": int(r.year), "month": int(r.month), "borrow_count": r.borrow_count} for r in rows]


@router.get("")
def all_reports(db: Session = Depends(get_db), current_user: User = Depends(require_staff)):
    return {
        "most_borrowed_books": most_borrowed_books(db, current_user),
        "active_users": active_users(db, current_user),
        "borrowed_books": currently_borrowed_books(db, current_user),
        "overdue_books": overdue_books(db, current_user),
        "monthly_borrowing_statistics": monthly_borrowing_statistics(db, current_user),
    }

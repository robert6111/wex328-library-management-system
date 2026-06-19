import os
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..database import get_db
from ..dependencies import get_current_user, require_staff
from ..models import Book, BorrowTransaction, Reservation, User
from ..schemas import BorrowCreate, BorrowOut, ReturnCreate

router = APIRouter(tags=["Borrowing and Returning"])
DEFAULT_BORROW_DAYS = int(os.getenv("DEFAULT_BORROW_DAYS", "14"))


@router.post("/borrow", response_model=BorrowOut, status_code=201)
def borrow_book(payload: BorrowCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    book = db.query(Book).filter(Book.isbn == payload.isbn).first()
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")

    active_same_book = db.query(BorrowTransaction).filter(
        BorrowTransaction.user_id == current_user.id,
        BorrowTransaction.isbn == payload.isbn,
        BorrowTransaction.status == "borrowed",
    ).first()
    if active_same_book:
        raise HTTPException(status_code=400, detail="You already have an active borrowing transaction for this book")

    if book.available_copies <= 0:
        raise HTTPException(status_code=400, detail="Book is unavailable. Please create a reservation instead")

    book.available_copies -= 1
    transaction = BorrowTransaction(
        user_id=current_user.id,
        isbn=book.isbn,
        borrow_date=datetime.utcnow(),
        due_date=datetime.utcnow() + timedelta(days=DEFAULT_BORROW_DAYS),
        status="borrowed",
    )
    db.add(transaction)

    active_reservation = db.query(Reservation).filter(
        Reservation.user_id == current_user.id,
        Reservation.isbn == book.isbn,
        Reservation.status == "active",
    ).first()
    if active_reservation:
        active_reservation.status = "fulfilled"

    db.commit()
    db.refresh(transaction)
    return transaction


@router.post("/return", response_model=BorrowOut)
def return_book(payload: ReturnCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    query = db.query(BorrowTransaction).filter(
        BorrowTransaction.transaction_id == payload.transaction_id,
        BorrowTransaction.status == "borrowed",
    )

    if current_user.role == "student":
        query = query.filter(BorrowTransaction.user_id == current_user.id)

    transaction = query.first()
    if not transaction:
        raise HTTPException(status_code=404, detail="Active borrow transaction not found")

    book = db.query(Book).filter(Book.isbn == transaction.isbn).first()
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")

    transaction.return_date = datetime.utcnow()
    transaction.status = "returned"
    book.available_copies = min(book.available_copies + 1, book.total_copies)
    db.commit()
    db.refresh(transaction)
    return transaction


@router.get("/borrow/history", response_model=list[BorrowOut])
def my_history(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return db.query(BorrowTransaction).filter(
        BorrowTransaction.user_id == current_user.id
    ).order_by(BorrowTransaction.borrow_date.desc()).all()


@router.get("/borrow/all", response_model=list[BorrowOut])
def all_borrow_transactions(db: Session = Depends(get_db), current_user: User = Depends(require_staff)):
    return db.query(BorrowTransaction).order_by(BorrowTransaction.borrow_date.desc()).limit(500).all()

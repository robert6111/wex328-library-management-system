from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..database import get_db
from ..dependencies import get_current_user, require_staff
from ..models import Book, Reservation, User
from ..schemas import ReservationCreate, ReservationOut

router = APIRouter(prefix="/reservations", tags=["Reservations"])


@router.post("", response_model=ReservationOut, status_code=201)
def create_reservation(payload: ReservationCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    book = db.query(Book).filter(Book.isbn == payload.isbn).first()
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")

    if book.available_copies > 0:
        raise HTTPException(status_code=400, detail="Book is available, so reservation is not necessary")

    existing = db.query(Reservation).filter(
        Reservation.user_id == current_user.id,
        Reservation.isbn == payload.isbn,
        Reservation.status == "active",
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="You already have an active reservation for this book")

    reservation = Reservation(user_id=current_user.id, isbn=payload.isbn, status="active")
    db.add(reservation)
    db.commit()
    db.refresh(reservation)
    return reservation


@router.get("/me", response_model=list[ReservationOut])
def my_reservations(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return db.query(Reservation).filter(
        Reservation.user_id == current_user.id
    ).order_by(Reservation.reservation_date.desc()).all()


@router.get("", response_model=list[ReservationOut])
def all_reservations(db: Session = Depends(get_db), current_user: User = Depends(require_staff)):
    return db.query(Reservation).order_by(Reservation.reservation_date.desc()).limit(500).all()

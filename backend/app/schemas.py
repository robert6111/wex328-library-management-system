from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, Field


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserCreate(BaseModel):
    full_name: str = Field(min_length=2, max_length=150)
    email: EmailStr
    password: str = Field(min_length=6, max_length=72)


class UserLogin(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=72)


class UserOut(BaseModel):
    id: int
    full_name: str
    email: EmailStr
    role: str
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class BookBase(BaseModel):
    isbn: str = Field(min_length=3, max_length=40)
    title: str = Field(min_length=1)
    author: Optional[str] = None
    publisher: Optional[str] = None
    publication_year: Optional[int] = Field(default=None, ge=0, le=2100)
    total_copies: int = Field(default=1, ge=1)


class BookCreate(BookBase):
    pass


class BookUpdate(BaseModel):
    title: Optional[str] = None
    author: Optional[str] = None
    publisher: Optional[str] = None
    publication_year: Optional[int] = Field(default=None, ge=0, le=2100)
    total_copies: Optional[int] = Field(default=None, ge=1)
    available_copies: Optional[int] = Field(default=None, ge=0)


class BookOut(BaseModel):
    isbn: str
    title: str
    author: Optional[str]
    publisher: Optional[str]
    publication_year: Optional[int]
    total_copies: int
    available_copies: int
    availability_status: str

    class Config:
        from_attributes = True


class BorrowCreate(BaseModel):
    isbn: str


class ReturnCreate(BaseModel):
    transaction_id: int


class BorrowOut(BaseModel):
    transaction_id: int
    user_id: int
    isbn: str
    borrow_date: datetime
    due_date: datetime
    return_date: Optional[datetime]
    status: str

    class Config:
        from_attributes = True


class ReservationCreate(BaseModel):
    isbn: str


class ReservationOut(BaseModel):
    reservation_id: int
    user_id: int
    isbn: str
    reservation_date: datetime
    status: str

    class Config:
        from_attributes = True

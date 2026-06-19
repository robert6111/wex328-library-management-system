from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .auth import get_password_hash
from .database import Base, SessionLocal, engine
from .models import User
from .api import auth, books, borrow, reservations, reports, users

app = FastAPI(
    title="Library Management System API",
    description="WEX 328 Phase 2 Library Management System built with Python FastAPI, SQL database, and Docker.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup_event():
    Base.metadata.create_all(bind=engine)
    create_default_staff_accounts()


def create_default_staff_accounts():
    db = SessionLocal()
    try:
        defaults = [
            ("System Administrator", "admin@librarysystem.com", "Admin123!", "administrator"),
            ("Library Staff", "librarian@librarysystem.com", "Librarian123!", "librarian"),
        ]
        for full_name, email, password, role in defaults:
            existing = db.query(User).filter(User.email == email).first()
            if not existing:
                db.add(User(full_name=full_name, email=email, hashed_password=get_password_hash(password), role=role))
        db.commit()
    finally:
        db.close()


@app.get("/", tags=["Health"])
def root():
    return {"message": "Library Management System API is running"}


@app.get("/health", tags=["Health"])
def health_check():
    return {"status": "healthy"}


app.include_router(auth.router)
app.include_router(users.router)
app.include_router(books.router)
app.include_router(borrow.router)
app.include_router(reservations.router)
app.include_router(reports.router)

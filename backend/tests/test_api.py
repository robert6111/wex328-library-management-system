import os

os.environ["DATABASE_URL"] = "sqlite:///./test_library.db"
os.environ["SECRET_KEY"] = "test-secret-key"

from fastapi.testclient import TestClient  # noqa: E402
from app.database import Base, engine  # noqa: E402
from app.main import app, create_default_staff_accounts  # noqa: E402

client = TestClient(app)


def setup_module(module):
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    create_default_staff_accounts()


def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_register_login_and_book_flow():
    user = {
        "full_name": "Test Student",
        "email": "student@example.com",
        "password": "Student123!",
    }
    response = client.post("/auth/register", json=user)
    assert response.status_code == 201

    login = client.post("/auth/login", json={"email": user["email"], "password": user["password"]})
    assert login.status_code == 200
    student_token = login.json()["access_token"]

    admin_login = client.post("/auth/login", json={"email": "admin@librarysystem.com", "password": "Admin123!"})
    assert admin_login.status_code == 200
    admin_token = admin_login.json()["access_token"]

    book = {
        "isbn": "TEST-ISBN-1",
        "title": "Clean Code for Students",
        "author": "A. Teacher",
        "publisher": "Campus Press",
        "publication_year": 2025,
        "total_copies": 1,
    }
    add_book = client.post("/books", json=book, headers={"Authorization": f"Bearer {admin_token}"})
    assert add_book.status_code == 201

    borrow = client.post("/borrow", json={"isbn": book["isbn"]}, headers={"Authorization": f"Bearer {student_token}"})
    assert borrow.status_code == 201
    transaction_id = borrow.json()["transaction_id"]

    reserve_unnecessary = client.post("/reservations", json={"isbn": book["isbn"]}, headers={"Authorization": f"Bearer {student_token}"})
    assert reserve_unnecessary.status_code == 201 or reserve_unnecessary.status_code == 400

    returned = client.post("/return", json={"transaction_id": transaction_id}, headers={"Authorization": f"Bearer {student_token}"})
    assert returned.status_code == 200
    assert returned.json()["status"] == "returned"


def test_import_books_endpoint():
    admin_login = client.post("/auth/login", json={"email": "admin@librarysystem.com", "password": "Admin123!"})
    assert admin_login.status_code == 200
    admin_token = admin_login.json()["access_token"]

    csv_content = (
        "ISBN,Book-Title,Book-Author,Year-Of-Publication,Publisher\n"
        "IMPORT-ISBN-1,Imported Book,Import Author,2024,Import Press\n"
    )
    response = client.post(
        "/books/import",
        files={"file": ("books.csv", csv_content, "text/csv")},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["inserted"] >= 1 or data["updated"] >= 1

    found = client.get("/books?search=Imported%20Book")
    assert found.status_code == 200
    assert any(book["isbn"] == "IMPORT-ISBN-1" for book in found.json())

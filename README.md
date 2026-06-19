# Library Management System - WEX 328 Phase 2


## Student Information

| Item | Details |
|---|---|
| Name | Robert Kunenga |
| Course | WEX 328 Workplace Experience |
| Project | Library Management System |
| Technology | Python FastAPI, PostgreSQL, Docker |
| Dataset | Kaggle Books Dataset |

This is my Phase 2 project for **WEX 328 Workplace Experience**. Prepared by **Robert Kunenga**. I chose **Project 1: Library Management System** and developed it using **Python FastAPI**, **SQL database**, and **Docker**.

The system is built as a small real library platform where students can search books, borrow available books, reserve unavailable books, and view their own borrowing history. Librarians/admins can manage books, users, and reports.

---

## 1. Project Summary

The project implements a complete Library Management System with:

- User registration, login, and logout flow
- Secure password hashing
- Role-based access control
- Book catalog imported from the Kaggle Books Dataset
- Book search and filtering
- Book borrowing and return process
- Reservation process when a book is unavailable
- Transaction history for users
- Reports and analytics for librarians/admins
- REST API endpoints
- Docker setup with frontend, backend, and database containers

---

## 2. Technology Used

| Part | Technology |
|---|---|
| Backend/API | Python FastAPI |
| Database ORM | SQLAlchemy |
| SQL Database | PostgreSQL in Docker, SQLite fallback for local testing |
| Authentication | JWT access token |
| Password Security | bcrypt hashing through Passlib |
| Frontend | HTML, CSS, JavaScript served by Nginx |
| Containers | Docker and Docker Compose |
| Dataset Processing | Python CSV importer |

---

## 3. Project Structure

```text
library_management_system/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   ├── auth.py
│   │   │   ├── books.py
│   │   │   ├── borrow.py
│   │   │   ├── reports.py
│   │   │   ├── reservations.py
│   │   │   └── users.py
│   │   ├── auth.py
│   │   ├── database.py
│   │   ├── dependencies.py
│   │   ├── main.py
│   │   ├── models.py
│   │   └── schemas.py
│   ├── scripts/
│   │   └── import_books.py
│   ├── tests/
│   │   └── test_api.py
│   ├── Dockerfile
│   └── requirements.txt
├── data/
│   ├── raw/
│   │   └── .gitkeep
│   └── sample_books.csv
├── docs/
│   ├── api_examples.md
│   ├── commit_plan.md
│   └── database_schema.sql
├── frontend/
│   ├── Dockerfile
│   ├── app.js
│   ├── index.html
│   ├── nginx.conf
│   └── styles.css
├── .env.example
├── docker-compose.yml
├── REPORT.md
└── SUBMISSION_CHECKLIST.md
```

---

## 4. Dataset

The project expects the Kaggle Books Dataset:

**Dataset:** `saurabhbagchi/books-dataset`

Usually the file is named something like:

```text
Books.csv
```

The importer supports the common Kaggle columns:

- `ISBN`
- `Book-Title`
- `Book-Author`
- `Year-Of-Publication`
- `Publisher`

A small sample file is already included in `data/sample_books.csv` so the system can be tested immediately even before adding the full Kaggle dataset.

---

## 5. How to Run With Docker

Make sure Docker Desktop is running, then run:

```bash
cp .env.example .env
docker compose up --build
```

Open the frontend:

```text
http://localhost:8080
```

Open the backend API documentation:

```text
http://localhost:8000/docs
```

---

## 6. Default Accounts Created Automatically

When the backend starts, it creates two demo staff accounts if they do not already exist.

| Role | Email | Password |
|---|---|---|
| Admin | admin@librarysystem.com | Admin123! |
| Librarian | librarian@librarysystem.com | Librarian123! |

For students, use the registration form or the API endpoint:

```text
POST /auth/register
```

---

## 7. Importing the Kaggle Books Dataset

You can import books in two ways.

### Method 1: Import from the frontend

1. Login as the admin or librarian.
2. Go to the **Import Books** section.
3. Choose a CSV or Excel file.
4. Click **Import Books**.

### Method 2: Import from CMD/Docker

After downloading the dataset from Kaggle, put the file here:

```text
data/raw/Books.csv
```

Then run:

```bash
docker compose exec backend python scripts/import_books.py /data/raw/Books.csv
```

To import the included sample file instead:

```bash
docker compose exec backend python scripts/import_books.py /data/sample_books.csv
```

The import script cleans the dataset by:

- Normalizing ISBN values
- Removing empty ISBN/title rows
- Removing duplicate ISBN records
- Cleaning author and publisher text
- Converting publication year into a valid integer where possible
- Giving each book at least one available copy

---

## 8. Main API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| `POST` | `/auth/register` | Register a new student account |
| `POST` | `/auth/login` | Login and receive JWT token |
| `POST` | `/auth/logout` | Logout message endpoint |
| `GET` | `/books` | List/search/filter books |
| `POST` | `/books` | Add a book, staff only |
| `POST` | `/books/import` | Import books from CSV/Excel, staff only |
| `PUT` | `/books/{isbn}` | Update book, staff only |
| `DELETE` | `/books/{isbn}` | Delete book, staff only |
| `GET` | `/users` | View users, staff only |
| `POST` | `/borrow` | Borrow an available book |
| `POST` | `/return` | Return a borrowed book |
| `GET` | `/borrow/history` | View personal transaction history |
| `POST` | `/reservations` | Reserve an unavailable book |
| `GET` | `/reports` | View all report summaries, staff only |

---

## 9. Roles and Permissions

### Administrator

- Can view users
- Can manage books
- Can view all reports
- Can borrow/return books for testing

### Librarian

- Can manage books
- Can view reports
- Can view users
- Can borrow/return books

### Student

- Can register and login
- Can search books
- Can borrow books
- Can return books
- Can reserve unavailable books
- Can view personal borrowing history

---

## 10. Database Tables

The system includes the required core tables:

- `books`
- `users`
- `borrow_transactions`
- `reservations`

More details are in:

```text
docs/database_schema.sql
```

---

## 11. Reports Included

The system provides these reports:

- Most borrowed books
- Active users
- Currently borrowed books
- Overdue books
- Monthly borrowing statistics

They are available from:

```text
GET /reports
```

There are also separate report endpoints for each report.

---

## 12. GitHub Submission Notes

Before submission:

1. Push this whole folder to GitHub.
2. Keep meaningful commits. A suggested commit plan is inside `docs/commit_plan.md`.
3. Add screenshots of the frontend and Swagger API page inside `docs/screenshots/`.
4. Add your GitHub link to the Forms link together with your DataCamp certificates and report.

---

## 13. Why I Designed It This Way

I used FastAPI because it is simple to understand, fast to develop, and it automatically gives Swagger documentation. PostgreSQL is used in Docker because the project needs an SQL database, while SQLite is still supported for quick local testing. I kept the frontend simple because the main purpose of the project is the library business logic, database operations, authentication, and REST API.

The project is intentionally written in a clear student style so that the logic can be explained during evaluation.

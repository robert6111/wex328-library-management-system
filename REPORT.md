# WEX 328 Phase 2 Project Report


## Student Information

| Item | Details |
|---|---|
| Name | Robert Kunenga |
| Course | WEX 328 Workplace Experience |
| Project | Library Management System |
| Technology | Python FastAPI, PostgreSQL, Docker |
| Dataset | Kaggle Books Dataset |

## Project Title

**Library Management System**

## Student Project Choice

For Phase 2, I selected **Project 1: Library Management System**. This report was prepared by **Robert Kunenga**. I built the project with **Python FastAPI**, an **SQL database**, and **Docker**.

## 1. Introduction

The aim of this project is to create a practical Library Management System that can be used by students and library staff. The system allows users to register, login, search for books, borrow books, return books, reserve unavailable books, and view borrowing history. It also gives librarians and administrators the ability to manage the book catalog and view reports.

This project is not only a simple database project. I designed it as a small full-stack system with a backend API, frontend page, SQL database, authentication, authorization, and Docker containers.

## 2. Requirements I Focused On

The required project points were:

- Use the Books dataset from Kaggle as the initial library inventory
- Clean the dataset
- Transfer the dataset into an SQL database
- Create tables for books, users, borrow transactions, and reservations
- Add user registration, login, and logout
- Store passwords securely using hashing
- Support administrator, librarian, and student roles
- Allow book add, update, delete, and search
- Show book availability
- Allow borrowing and returning books
- Allow users to view transaction history
- Allow reservations when books are unavailable
- Prevent duplicate active reservations
- Provide reports and analytics
- Provide REST API endpoints
- Use Docker with frontend, backend, and database containers
- Use GitHub with meaningful commits

## 3. System Design

The system has three main parts:

### Backend/API

The backend is developed using FastAPI. It handles authentication, database operations, borrowing logic, reservation logic, and reporting.

### Database

The project uses PostgreSQL when running with Docker. SQLAlchemy is used to connect the Python code to the database. For easier testing, the system can also run with SQLite.

### Frontend

The frontend is a simple HTML/CSS/JavaScript page. It allows users to register, login, search books, borrow books, reserve books, return books, and view reports.

## 4. Database Design

The database contains four required tables:

### Books

Stores ISBN, book title, author, publisher, publication year, total copies, and available copies.

### Users

Stores user name, email, hashed password, role, and account status.

### BorrowTransactions

Stores borrowing records, due dates, return dates, and transaction status.

### Reservations

Stores reservation records, reservation status, user, and book information.

## 5. Authentication and Authorization

The system uses JWT tokens for login. Passwords are not stored as plain text. They are hashed using bcrypt before being saved in the database.

The system has three roles:

- Administrator
- Librarian
- Student

Only administrators and librarians can add, update, or delete books. Students can search, borrow, return, reserve, and view their own history.

## 6. Book Catalog and Dataset Cleaning

The book catalog is imported from the Kaggle Books Dataset. The importer script cleans the CSV file before inserting it into the database.

The cleaning process includes:

- Removing empty ISBN values
- Removing empty book titles
- Removing duplicate ISBN records
- Cleaning author and publisher names
- Converting publication year to a valid number
- Creating total and available copies for each book

## 7. Borrowing Logic

When a user borrows a book, the system checks if the book exists and if there is at least one available copy. If the book is available, a borrow transaction is created and the available copy count is reduced.

A due date is automatically created. The default borrowing period is 14 days.

## 8. Returning Logic

When a user returns a book, the system updates the transaction status to returned, stores the return date, and increases the number of available copies.

## 9. Reservation Logic

If a book is unavailable, a user can create a reservation. The system prevents the same user from creating duplicate active reservations for the same book.

## 10. Reports and Analytics

The system includes the required reports:

- Most borrowed books
- Active users
- Borrowed books
- Overdue books
- Monthly borrowing statistics

These reports help librarians understand how the library is being used.

## 11. REST API

The project includes REST API endpoints such as:

- `GET /books`
- `POST /books`
- `GET /users`
- `POST /borrow`
- `POST /return`
- `GET /reports`

FastAPI also provides automatic API documentation at `/docs`.

## 12. Docker Usage

The system supports the required Docker architecture:

- Frontend container
- Backend/API container
- Database container

The `docker-compose.yml` file starts all services together.

## 13. Conclusion

This project helped me apply database design, REST API development, authentication, authorization, Docker usage, and business logic implementation. I tried to keep the system clear, practical, and easy to explain as a student project, while still covering the required features from the Phase 2 instructions.

# API Examples

These examples can be tested in FastAPI Swagger at:

```text
http://localhost:8000/docs
```

## Register Student

```http
POST /auth/register
Content-Type: application/json

{
  "full_name": "Robert Student",
  "email": "student@example.com",
  "password": "Student123!"
}
```

## Login

```http
POST /auth/login
Content-Type: application/json

{
  "email": "admin@librarysystem.com",
  "password": "Admin123!"
}
```

Copy the `access_token` and click **Authorize** in Swagger.

## Search Books

```http
GET /books?search=python
```

## Add Book

```http
POST /books
Authorization: Bearer YOUR_TOKEN
Content-Type: application/json

{
  "isbn": "9780000000001",
  "title": "Database Systems for Students",
  "author": "Campus Author",
  "publisher": "Campus Press",
  "publication_year": 2026,
  "total_copies": 3
}
```


## Import Books

Use this endpoint as an administrator or librarian. In Swagger, click **Try it out**, choose a CSV/Excel file, then execute.

```http
POST /books/import
Authorization: Bearer YOUR_TOKEN
Content-Type: multipart/form-data

file: Books.csv
```

The importer accepts Kaggle columns like `ISBN`, `Book-Title`, `Book-Author`, `Year-Of-Publication`, and `Publisher`.

## Borrow Book

```http
POST /borrow
Authorization: Bearer YOUR_TOKEN
Content-Type: application/json

{
  "isbn": "9780000000001"
}
```

## Return Book

```http
POST /return
Authorization: Bearer YOUR_TOKEN
Content-Type: application/json

{
  "transaction_id": 1
}
```

## Reserve Unavailable Book

```http
POST /reservations
Authorization: Bearer YOUR_TOKEN
Content-Type: application/json

{
  "isbn": "9780000000001"
}
```

## Reports

```http
GET /reports
Authorization: Bearer YOUR_TOKEN
```

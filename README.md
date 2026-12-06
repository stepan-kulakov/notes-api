# notes-api

![Tests](https://github.com/stepan-kulakov/notes-api/actions/workflows/tests.yml/badge.svg)

A small REST API for notes built with FastAPI and SQLite. It supports creating, reading, searching, updating and deleting notes, validates all input, and is covered by automated pytest tests. Interactive API documentation is generated automatically.

## Endpoints

| Method | Path | Description |
| --- | --- | --- |
| POST | `/notes` | Create a note (returns 201) |
| GET | `/notes` | List all notes, newest first |
| GET | `/notes?search=text` | Find notes by text in the title or content |
| GET | `/notes/{id}` | Get one note (404 if it does not exist) |
| PUT | `/notes/{id}` | Replace the title and content of a note |
| DELETE | `/notes/{id}` | Delete a note (returns 204) |

Request body for `POST` and `PUT`:

```json
{
  "title": "Shopping",
  "content": "Milk and bread"
}
```

Rules: the title is required and must be 1-100 characters, the content is optional and can be up to 5000 characters. Leading and trailing spaces are removed. Invalid data returns 422.

Example response:

```json
{
  "title": "Shopping",
  "content": "Milk and bread",
  "id": 1,
  "created_at": "2026-12-06T11:02:00+00:00",
  "updated_at": "2026-12-06T11:02:00+00:00"
}
```

## Installation

```
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Usage

```
uvicorn main:app --reload
```

Open http://127.0.0.1:8000/docs for the interactive documentation, where every endpoint can be tried in the browser. The notes are stored in a local SQLite file `notes.db`, which is created automatically.

## Tests

```
pip install -r requirements-dev.txt
python -m pytest
```

The tests use a temporary database for every test and cover creating, listing, searching, reading, updating and deleting notes, input validation and 404 errors.

## How it works

- FastAPI routes receive and validate requests with Pydantic models.
- Every request gets its own SQLite connection through a FastAPI dependency (`get_db`) and all SQL queries use `?` placeholders to prevent SQL injection.
- The database table is created on startup.

## Limitations

- No authentication: every user sees all notes.
- A single SQLite file is enough for a small project, but not for many users at once.

## Technologies

Python, FastAPI, Pydantic, SQLite, pytest
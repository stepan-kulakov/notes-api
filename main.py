import os
import sqlite3
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Annotated, AsyncIterator, Iterator

from fastapi import Depends, FastAPI, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field

DB_PATH = Path(os.environ.get("NOTES_DB", Path(__file__).resolve().parent / "notes.db"))


class NoteIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    title: str = Field(min_length=1, max_length=100)
    content: str = Field(default="", max_length=5000)


class Note(NoteIn):
    id: int
    created_at: str
    updated_at: str


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def init_db() -> None:
    with sqlite3.connect(DB_PATH) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                content TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )


def get_db() -> Iterator[sqlite3.Connection]:
    connection = sqlite3.connect(DB_PATH, check_same_thread=False)
    connection.row_factory = sqlite3.Row
    try:
        yield connection
    finally:
        connection.close()


Db = Annotated[sqlite3.Connection, Depends(get_db)]


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    init_db()
    yield


app = FastAPI(
    title="Notes API",
    description="A small REST API for notes, built with FastAPI and SQLite.",
    lifespan=lifespan,
)


def fetch_note(db: sqlite3.Connection, note_id: int) -> Note:
    row = db.execute("SELECT * FROM notes WHERE id = ?", (note_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Note not found")
    return Note(**dict(row))


@app.post("/notes", response_model=Note, status_code=201)
def create_note(note: NoteIn, db: Db) -> Note:
    now = utc_now()
    cursor = db.execute(
        "INSERT INTO notes (title, content, created_at, updated_at) VALUES (?, ?, ?, ?)",
        (note.title, note.content, now, now),
    )
    db.commit()
    note_id = cursor.lastrowid
    if note_id is None:
        raise RuntimeError("Insert did not return an id")
    return fetch_note(db, note_id)


@app.get("/notes", response_model=list[Note])
def list_notes(
    db: Db,
    search: Annotated[str | None, Query(max_length=100)] = None,
) -> list[Note]:
    if search:
        pattern = f"%{search}%"
        rows = db.execute(
            "SELECT * FROM notes WHERE title LIKE ? OR content LIKE ? ORDER BY id DESC",
            (pattern, pattern),
        ).fetchall()
    else:
        rows = db.execute("SELECT * FROM notes ORDER BY id DESC").fetchall()
    return [Note(**dict(row)) for row in rows]


@app.get("/notes/{note_id}", response_model=Note)
def get_note(note_id: int, db: Db) -> Note:
    return fetch_note(db, note_id)


@app.put("/notes/{note_id}", response_model=Note)
def update_note(note_id: int, note: NoteIn, db: Db) -> Note:
    fetch_note(db, note_id)
    db.execute(
        "UPDATE notes SET title = ?, content = ?, updated_at = ? WHERE id = ?",
        (note.title, note.content, utc_now(), note_id),
    )
    db.commit()
    return fetch_note(db, note_id)


@app.delete("/notes/{note_id}", status_code=204)
def delete_note(note_id: int, db: Db) -> None:
    fetch_note(db, note_id)
    db.execute("DELETE FROM notes WHERE id = ?", (note_id,))
    db.commit()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}

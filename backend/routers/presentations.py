"""Core feature 1 — Presentations: add, view, edit, delete, search and filter."""
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator

from database import get_db, rows
from security import get_current_user, owner_filter

router = APIRouter(prefix="/api/presentations", tags=["Presentations"])

FileType = Literal["PPTX", "PDF"]
Category = Literal["Lecture", "Lab", "Seminar", "Project", "Other"]
Status = Literal["Draft", "Ready", "Archived"]


class PresentationIn(BaseModel):
    title: str = Field(min_length=3, max_length=100)
    description: str = Field(default="", max_length=300)
    file_type: FileType
    category: Category
    slide_count: int = Field(ge=1, le=500)
    status: Status = "Draft"

    @field_validator("title")
    @classmethod
    def title_ok(cls, v):
        v = v.strip()
        if len(v) < 3:
            raise ValueError("Title must be at least 3 characters")
        return v


def _get_owned(db, pid: int, user: dict):
    row = db.execute("SELECT * FROM presentations WHERE id = ?", (pid,)).fetchone()
    if row is None:
        raise HTTPException(404, "Presentation not found.")
    if user["role"] != "admin" and row["user_id"] != user["id"]:
        raise HTTPException(403, "You can only access your own presentations.")
    return row


@router.get("")
def list_presentations(q: str = "", file_type: Optional[FileType] = None, category: Optional[Category] = None,
                       status: Optional[Status] = None, user=Depends(get_current_user), db=Depends(get_db)):
    where, params = owner_filter(user, "p")
    sql = f"""SELECT p.*, u.full_name AS owner,
                (SELECT COUNT(*) FROM sessions s WHERE s.presentation_id = p.id) AS session_count
              FROM presentations p JOIN users u ON u.id = p.user_id
              WHERE {where} AND (p.title LIKE ? OR p.description LIKE ?)"""
    params += [f"%{q.strip()}%"] * 2
    for col, val in (("file_type", file_type), ("category", category), ("status", status)):
        if val:
            sql += f" AND p.{col} = ?"
            params.append(val)
    return rows(db.execute(sql + " ORDER BY p.updated_at DESC", params))


@router.get("/{pid}")
def get_presentation(pid: int, user=Depends(get_current_user), db=Depends(get_db)):
    return dict(_get_owned(db, pid, user))


@router.post("", status_code=201)
def create_presentation(data: PresentationIn, user=Depends(get_current_user), db=Depends(get_db)):
    cur = db.execute("""INSERT INTO presentations (user_id, title, description, file_type, category, slide_count, status)
                        VALUES (?,?,?,?,?,?,?)""",
                     (user["id"], data.title, data.description.strip(), data.file_type, data.category,
                      data.slide_count, data.status))
    return {"id": cur.lastrowid, "message": "Presentation added successfully."}


@router.put("/{pid}")
def update_presentation(pid: int, data: PresentationIn, user=Depends(get_current_user), db=Depends(get_db)):
    _get_owned(db, pid, user)
    db.execute("""UPDATE presentations SET title=?, description=?, file_type=?, category=?, slide_count=?, status=?,
                  updated_at=datetime('now') WHERE id=?""",
               (data.title, data.description.strip(), data.file_type, data.category, data.slide_count, data.status, pid))
    return {"message": "Presentation updated successfully."}


@router.delete("/{pid}")
def delete_presentation(pid: int, user=Depends(get_current_user), db=Depends(get_db)):
    _get_owned(db, pid, user)
    db.execute("DELETE FROM presentations WHERE id = ?", (pid,))
    return {"message": "Presentation deleted."}

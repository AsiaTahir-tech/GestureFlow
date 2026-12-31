"""Core feature 3 — Presentation Sessions & History."""
from datetime import date
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from database import get_db, rows
from security import get_current_user, owner_filter

router = APIRouter(prefix="/api/sessions", tags=["Sessions"])

Status = Literal["Planned", "Completed", "Cancelled"]


class SessionIn(BaseModel):
    presentation_id: int = Field(gt=0)
    session_date: date
    duration_minutes: int = Field(ge=1, le=600)
    audience: str = Field(min_length=2, max_length=80)
    status: Status = "Planned"
    notes: str = Field(default="", max_length=500)


def _get_owned(db, sid: int, user: dict):
    row = db.execute("SELECT * FROM sessions WHERE id = ?", (sid,)).fetchone()
    if row is None:
        raise HTTPException(404, "Session not found.")
    if user["role"] != "admin" and row["user_id"] != user["id"]:
        raise HTTPException(403, "You can only access your own sessions.")
    return row


def _check_presentation(db, pid: int, owner_id: int):
    row = db.execute("SELECT user_id FROM presentations WHERE id = ?", (pid,)).fetchone()
    if row is None:
        raise HTTPException(400, "Selected presentation does not exist.")
    if row["user_id"] != owner_id:
        raise HTTPException(400, "You can only create sessions for your own presentations.")


def _check_status_date(data: SessionIn):
    if data.status == "Completed" and data.session_date > date.today():
        raise HTTPException(400, "A session in the future cannot be marked as Completed.")


@router.get("")
def list_sessions(q: str = "", status: Optional[Status] = None, date_from: Optional[date] = None,
                  date_to: Optional[date] = None, presentation_id: Optional[int] = None,
                  user=Depends(get_current_user), db=Depends(get_db)):
    where, params = owner_filter(user, "s")
    sql = f"""SELECT s.*, p.title AS presentation_title, u.full_name AS owner,
                (SELECT COUNT(*) FROM gesture_events e WHERE e.session_id = s.id) AS gesture_count,
                (SELECT ROUND(100.0 * AVG(e.was_executed), 0) FROM gesture_events e WHERE e.session_id = s.id) AS accuracy
              FROM sessions s JOIN presentations p ON p.id = s.presentation_id JOIN users u ON u.id = s.user_id
              WHERE {where} AND (p.title LIKE ? OR s.audience LIKE ? OR s.notes LIKE ?)"""
    params += [f"%{q.strip()}%"] * 3
    if status:
        sql += " AND s.status = ?"
        params.append(status)
    if date_from:
        sql += " AND s.session_date >= ?"
        params.append(date_from.isoformat())
    if date_to:
        sql += " AND s.session_date <= ?"
        params.append(date_to.isoformat())
    if presentation_id:
        sql += " AND s.presentation_id = ?"
        params.append(presentation_id)
    return rows(db.execute(sql + " ORDER BY s.session_date DESC", params))


@router.get("/{sid}")
def get_session(sid: int, user=Depends(get_current_user), db=Depends(get_db)):
    row = dict(_get_owned(db, sid, user))
    row["events"] = rows(db.execute("""SELECT gesture_name, action, confidence, was_executed, created_at
                                       FROM gesture_events WHERE session_id = ? ORDER BY created_at""", (sid,)))
    return row


@router.post("", status_code=201)
def create_session(data: SessionIn, user=Depends(get_current_user), db=Depends(get_db)):
    _check_presentation(db, data.presentation_id, user["id"])
    _check_status_date(data)
    cur = db.execute("""INSERT INTO sessions (user_id, presentation_id, session_date, duration_minutes, audience, status, notes)
                        VALUES (?,?,?,?,?,?,?)""",
                     (user["id"], data.presentation_id, data.session_date.isoformat(), data.duration_minutes,
                      data.audience.strip(), data.status, data.notes.strip()))
    return {"id": cur.lastrowid, "message": "Session added successfully."}


@router.put("/{sid}")
def update_session(sid: int, data: SessionIn, user=Depends(get_current_user), db=Depends(get_db)):
    row = _get_owned(db, sid, user)
    _check_presentation(db, data.presentation_id, row["user_id"])
    _check_status_date(data)
    db.execute("""UPDATE sessions SET presentation_id=?, session_date=?, duration_minutes=?, audience=?, status=?, notes=?
                  WHERE id=?""",
               (data.presentation_id, data.session_date.isoformat(), data.duration_minutes, data.audience.strip(),
                data.status, data.notes.strip(), sid))
    return {"message": "Session updated successfully."}


@router.delete("/{sid}")
def delete_session(sid: int, user=Depends(get_current_user), db=Depends(get_db)):
    _get_owned(db, sid, user)
    db.execute("DELETE FROM sessions WHERE id = ?", (sid,))
    return {"message": "Session deleted."}

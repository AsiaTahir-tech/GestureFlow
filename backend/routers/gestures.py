"""Core feature 2 — Gesture Mappings: which hand gesture triggers which action."""
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from database import ACTIONS, GESTURES, get_db, rows
from security import get_current_user, owner_filter

router = APIRouter(prefix="/api/gestures", tags=["Gesture Mappings"])

GestureName = Literal["Open palm", "Swipe right", "Swipe left", "Thumbs up", "Closed fist",
                      "Victory sign", "Pointing up", "OK sign"]
Action = Literal["Start presentation", "Next slide", "Previous slide", "Start / stop timer",
                 "Pause presentation", "End presentation", "Toggle laser pointer", "Black screen"]


class MappingIn(BaseModel):
    gesture_name: GestureName
    action: Action
    sensitivity: int = Field(ge=50, le=95)
    is_enabled: bool = True


def _get_owned(db, mid: int, user: dict):
    row = db.execute("SELECT * FROM gesture_mappings WHERE id = ?", (mid,)).fetchone()
    if row is None:
        raise HTTPException(404, "Gesture mapping not found.")
    if user["role"] != "admin" and row["user_id"] != user["id"]:
        raise HTTPException(403, "You can only access your own gesture mappings.")
    return row


@router.get("/options")
def options(user=Depends(get_current_user)):
    return {"gestures": GESTURES, "actions": ACTIONS}


@router.get("")
def list_mappings(q: str = "", action: Optional[Action] = None, enabled: Optional[bool] = None,
                  user=Depends(get_current_user), db=Depends(get_db)):
    where, params = owner_filter(user, "g")
    sql = f"""SELECT g.*, u.full_name AS owner FROM gesture_mappings g JOIN users u ON u.id = g.user_id
              WHERE {where} AND (g.gesture_name LIKE ? OR g.action LIKE ?)"""
    params += [f"%{q.strip()}%"] * 2
    if action:
        sql += " AND g.action = ?"
        params.append(action)
    if enabled is not None:
        sql += " AND g.is_enabled = ?"
        params.append(1 if enabled else 0)
    return rows(db.execute(sql + " ORDER BY u.full_name, g.id", params))


@router.post("", status_code=201)
def create_mapping(data: MappingIn, user=Depends(get_current_user), db=Depends(get_db)):
    if db.execute("SELECT 1 FROM gesture_mappings WHERE user_id = ? AND gesture_name = ?",
                  (user["id"], data.gesture_name)).fetchone():
        raise HTTPException(400, f"'{data.gesture_name}' is already mapped. Edit the existing mapping instead.")
    cur = db.execute("INSERT INTO gesture_mappings (user_id, gesture_name, action, sensitivity, is_enabled) VALUES (?,?,?,?,?)",
                     (user["id"], data.gesture_name, data.action, data.sensitivity, int(data.is_enabled)))
    return {"id": cur.lastrowid, "message": "Gesture mapping added successfully."}


@router.put("/{mid}")
def update_mapping(mid: int, data: MappingIn, user=Depends(get_current_user), db=Depends(get_db)):
    row = _get_owned(db, mid, user)
    clash = db.execute("SELECT 1 FROM gesture_mappings WHERE user_id = ? AND gesture_name = ? AND id != ?",
                       (row["user_id"], data.gesture_name, mid)).fetchone()
    if clash:
        raise HTTPException(400, f"'{data.gesture_name}' is already mapped to another action.")
    db.execute("UPDATE gesture_mappings SET gesture_name=?, action=?, sensitivity=?, is_enabled=? WHERE id=?",
               (data.gesture_name, data.action, data.sensitivity, int(data.is_enabled), mid))
    return {"message": "Gesture mapping updated successfully."}


@router.delete("/{mid}")
def delete_mapping(mid: int, user=Depends(get_current_user), db=Depends(get_db)):
    _get_owned(db, mid, user)
    db.execute("DELETE FROM gesture_mappings WHERE id = ?", (mid,))
    return {"message": "Gesture mapping deleted."}

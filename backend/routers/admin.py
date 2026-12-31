"""Admin-only user management."""
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from database import get_db, rows
from security import require_admin

router = APIRouter(prefix="/api/admin", tags=["Admin"])


class RoleIn(BaseModel):
    role: Literal["user", "admin"]


@router.get("/users")
def list_users(q: str = "", role: Optional[Literal["user", "admin"]] = None,
               admin=Depends(require_admin), db=Depends(get_db)):
    sql = """SELECT u.id, u.full_name, u.email, u.role, u.created_at,
               (SELECT COUNT(*) FROM presentations p WHERE p.user_id = u.id) AS presentations,
               (SELECT COUNT(*) FROM sessions s WHERE s.user_id = u.id) AS sessions
             FROM users u WHERE (u.full_name LIKE ? OR u.email LIKE ?)"""
    params = [f"%{q.strip()}%"] * 2
    if role:
        sql += " AND u.role = ?"
        params.append(role)
    return rows(db.execute(sql + " ORDER BY u.created_at DESC", params))


@router.put("/users/{user_id}/role")
def change_role(user_id: int, data: RoleIn, admin=Depends(require_admin), db=Depends(get_db)):
    if user_id == admin["id"]:
        raise HTTPException(400, "You cannot change your own role.")
    if db.execute("UPDATE users SET role = ? WHERE id = ?", (data.role, user_id)).rowcount == 0:
        raise HTTPException(404, "User not found.")
    return {"message": f"Role changed to {data.role}."}


@router.delete("/users/{user_id}")
def delete_user(user_id: int, admin=Depends(require_admin), db=Depends(get_db)):
    if user_id == admin["id"]:
        raise HTTPException(400, "You cannot delete your own account.")
    if db.execute("DELETE FROM users WHERE id = ?", (user_id,)).rowcount == 0:
        raise HTTPException(404, "User not found.")
    return {"message": "User and all their data deleted."}

"""Register, login, and the logged-in user's own profile."""
from fastapi import APIRouter, Depends, HTTPException
import re

from pydantic import AfterValidator, BaseModel, Field, field_validator
from typing import Annotated

from database import get_db
from security import create_token, get_current_user, hash_password, verify_password

router = APIRouter(prefix="/api/auth", tags=["Auth & Profile"])

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[a-zA-Z]{2,}$")


def _check_email(v: str) -> str:
    v = v.strip().lower()
    if not EMAIL_RE.match(v):
        raise ValueError("Please enter a valid email address")
    return v


EmailStr = Annotated[str, AfterValidator(_check_email)]


def _check_password(v: str) -> str:
    if len(v) < 8 or not any(c.isdigit() for c in v) or not any(c.isalpha() for c in v):
        raise ValueError("Password must be at least 8 characters and contain letters and numbers")
    return v


class RegisterIn(BaseModel):
    full_name: str = Field(min_length=3, max_length=60)
    email: EmailStr
    password: str

    _pw = field_validator("password")(_check_password)

    @field_validator("full_name")
    @classmethod
    def name_ok(cls, v):
        v = v.strip()
        if len(v) < 3:
            raise ValueError("Full name must be at least 3 characters")
        return v


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1)


class ProfileIn(BaseModel):
    full_name: str = Field(min_length=3, max_length=60)
    email: EmailStr


class PasswordIn(BaseModel):
    current_password: str = Field(min_length=1)
    new_password: str

    _pw = field_validator("new_password")(_check_password)


@router.post("/register", status_code=201)
def register(data: RegisterIn, db=Depends(get_db)):
    email = data.email.lower()
    if db.execute("SELECT 1 FROM users WHERE email = ?", (email,)).fetchone():
        raise HTTPException(400, "An account with this email already exists.")
    cur = db.execute("INSERT INTO users (full_name, email, password_hash, role) VALUES (?,?,?, 'user')",
                     (data.full_name, email, hash_password(data.password)))
    # every new user starts with the default gesture mappings
    for g, a, s, en in [("Open palm", "Start presentation", 75, 1), ("Swipe right", "Next slide", 75, 1),
                        ("Swipe left", "Previous slide", 75, 1), ("Thumbs up", "Start / stop timer", 80, 1),
                        ("Closed fist", "Pause presentation", 80, 1)]:
        db.execute("INSERT INTO gesture_mappings (user_id, gesture_name, action, sensitivity, is_enabled) VALUES (?,?,?,?,?)",
                   (cur.lastrowid, g, a, s, en))
    user = {"id": cur.lastrowid, "full_name": data.full_name, "email": email, "role": "user"}
    return {"token": create_token(user["id"], "user"), "user": user, "message": "Account created successfully."}


@router.post("/login")
def login(data: LoginIn, db=Depends(get_db)):
    row = db.execute("SELECT * FROM users WHERE email = ?", (data.email.lower(),)).fetchone()
    if row is None or not verify_password(data.password, row["password_hash"]):
        raise HTTPException(401, "Wrong email or password.")
    user = {k: row[k] for k in ("id", "full_name", "email", "role", "created_at")}
    return {"token": create_token(row["id"], row["role"]), "user": user, "message": f"Welcome back, {row['full_name']}!"}


@router.get("/me")
def me(user=Depends(get_current_user), db=Depends(get_db)):
    stats = {
        "presentations": db.execute("SELECT COUNT(*) FROM presentations WHERE user_id = ?", (user["id"],)).fetchone()[0],
        "sessions": db.execute("SELECT COUNT(*) FROM sessions WHERE user_id = ?", (user["id"],)).fetchone()[0],
        "mappings": db.execute("SELECT COUNT(*) FROM gesture_mappings WHERE user_id = ?", (user["id"],)).fetchone()[0],
    }
    return {**user, "stats": stats}


@router.put("/me")
def update_profile(data: ProfileIn, user=Depends(get_current_user), db=Depends(get_db)):
    email = data.email.lower()
    clash = db.execute("SELECT 1 FROM users WHERE email = ? AND id != ?", (email, user["id"])).fetchone()
    if clash:
        raise HTTPException(400, "This email is already used by another account.")
    db.execute("UPDATE users SET full_name = ?, email = ? WHERE id = ?", (data.full_name.strip(), email, user["id"]))
    return {"user": {**user, "full_name": data.full_name.strip(), "email": email}, "message": "Profile updated successfully."}


@router.put("/me/password")
def change_password(data: PasswordIn, user=Depends(get_current_user), db=Depends(get_db)):
    row = db.execute("SELECT password_hash FROM users WHERE id = ?", (user["id"],)).fetchone()
    if not verify_password(data.current_password, row["password_hash"]):
        raise HTTPException(400, "Current password is incorrect.")
    db.execute("UPDATE users SET password_hash = ? WHERE id = ?", (hash_password(data.new_password), user["id"]))
    return {"message": "Password changed successfully."}

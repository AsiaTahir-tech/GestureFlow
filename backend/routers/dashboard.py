"""Dashboard numbers — every value is calculated from the database."""
from fastapi import APIRouter, Depends

from database import get_db, rows
from security import get_current_user

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


@router.get("")
def dashboard(user=Depends(get_current_user), db=Depends(get_db)):
    is_admin = user["role"] == "admin"
    # admins see the whole system, users see only their own data
    w, p = ("1=1", []) if is_admin else ("s.user_id = ?", [user["id"]])
    wp, pp = ("1=1", []) if is_admin else ("user_id = ?", [user["id"]])

    def one(sql, params):
        return db.execute(sql, params).fetchone()[0]

    stats = {
        "presentations": one(f"SELECT COUNT(*) FROM presentations WHERE {wp}", pp),
        "ready_presentations": one(f"SELECT COUNT(*) FROM presentations WHERE status = 'Ready' AND {wp}", pp),
        "sessions_completed": one(f"SELECT COUNT(*) FROM sessions s WHERE s.status = 'Completed' AND {w}", p),
        "sessions_planned": one(f"SELECT COUNT(*) FROM sessions s WHERE s.status = 'Planned' AND {w}", p),
        "gestures_recognised": one(f"SELECT COUNT(*) FROM gesture_events e JOIN sessions s ON s.id = e.session_id WHERE {w}", p),
        "accuracy": one(f"""SELECT ROUND(100.0 * AVG(e.was_executed), 1) FROM gesture_events e
                            JOIN sessions s ON s.id = e.session_id WHERE {w}""", p) or 0,
        "minutes_presented": one(f"SELECT COALESCE(SUM(duration_minutes), 0) FROM sessions s WHERE s.status = 'Completed' AND {w}", p),
        "active_mappings": one(f"SELECT COUNT(*) FROM gesture_mappings WHERE is_enabled = 1 AND {wp}", pp),
    }
    if is_admin:
        stats["users"] = one("SELECT COUNT(*) FROM users", [])
        stats["admins"] = one("SELECT COUNT(*) FROM users WHERE role = 'admin'", [])

    gestures_by_type = rows(db.execute(f"""SELECT e.gesture_name AS label, COUNT(*) AS value FROM gesture_events e
        JOIN sessions s ON s.id = e.session_id WHERE {w} GROUP BY e.gesture_name ORDER BY value DESC""", p))
    sessions_by_month = rows(db.execute(f"""SELECT substr(s.session_date, 1, 7) AS label, COUNT(*) AS value
        FROM sessions s WHERE s.status = 'Completed' AND {w} GROUP BY label ORDER BY label DESC LIMIT 6""", p))[::-1]
    presentations_by_status = rows(db.execute(f"""SELECT status AS label, COUNT(*) AS value FROM presentations
        WHERE {wp} GROUP BY status""", pp))
    recent_sessions = rows(db.execute(f"""SELECT s.id, s.session_date, s.status, s.duration_minutes, p.title,
        u.full_name AS owner FROM sessions s JOIN presentations p ON p.id = s.presentation_id
        JOIN users u ON u.id = s.user_id WHERE {w} ORDER BY s.session_date DESC LIMIT 6""", p))

    return {"role": user["role"], "stats": stats, "gestures_by_type": gestures_by_type,
            "sessions_by_month": sessions_by_month, "presentations_by_status": presentations_by_status,
            "recent_sessions": recent_sessions}

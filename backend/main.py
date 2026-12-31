"""GestureFlow — Sprint 2 backend.

Run from the backend folder:   python main.py
Then open:                     http://localhost:8000
"""
import importlib
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from database import init_db
from routers import admin, auth, dashboard

app = FastAPI(title="GestureFlow API", version="2.0")

FIELD_NAMES = {"full_name": "Full name", "slide_count": "Slides", "file_type": "File type",
               "gesture_name": "Gesture", "duration_minutes": "Duration", "session_date": "Date",
               "presentation_id": "Presentation", "new_password": "New password",
               "current_password": "Current password"}


@app.exception_handler(RequestValidationError)
async def friendly_validation_error(request: Request, exc: RequestValidationError):
    """Turn Pydantic's technical errors into one clear sentence for the user."""
    err = exc.errors()[0]
    field = str(err["loc"][-1]) if err.get("loc") else "Input"
    label = FIELD_NAMES.get(field, field.replace("_", " ").capitalize())
    t, ctx = err["type"], err.get("ctx", {})
    if t == "value_error":                       # our own messages are already full sentences
        msg = err["msg"].replace("Value error, ", "")
        return JSONResponse(status_code=422, content={"detail": msg + "."})
    if t == "missing" or (t == "string_too_short" and not err.get("input")):
        msg = "is required"
    elif t == "string_too_short":
        msg = f"must be at least {ctx['min_length']} characters"
    elif t == "string_too_long":
        msg = f"must be at most {ctx['max_length']} characters"
    elif t in ("greater_than_equal", "greater_than"):
        msg = f"must be at least {ctx.get('ge', ctx.get('gt', 0) + 1)}"
    elif t in ("less_than_equal", "less_than"):
        msg = f"must be at most {ctx.get('le', ctx.get('lt'))}"
    elif t in ("literal_error", "enum"):
        msg = "has an invalid choice"
    else:
        msg = "has an invalid value"
    return JSONResponse(status_code=422, content={"detail": f"{label} {msg}."})


app.include_router(auth.router)
app.include_router(dashboard.router)
app.include_router(admin.router)

# Each core feature lives on its own GitHub branch. A router is loaded only once its file exists,
# so the app keeps working before and after every feature branch is merged.
FEATURES = []
for name in ("presentations", "gestures", "sessions"):
    try:
        module = importlib.import_module(f"routers.{name}")
        app.include_router(module.router)
        FEATURES.append(name)
    except ModuleNotFoundError:
        pass


@app.get("/api/features")
def features():
    return {"features": FEATURES}


@app.on_event("startup")
def startup():
    init_db()


FRONTEND = Path(__file__).resolve().parent.parent / "frontend"


@app.get("/")
def home():
    return RedirectResponse("/login.html")


app.mount("/", StaticFiles(directory=FRONTEND, html=True), name="frontend")

if __name__ == "__main__":
    import uvicorn
    print("\n  GestureFlow is running -> open http://localhost:8000 in your browser\n")
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=False)

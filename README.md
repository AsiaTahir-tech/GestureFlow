# GestureFlow

**AI Gesture-Controlled Presentation Assistant** — Operating Systems Lab project, Department of Computer Science, University of Management and Technology (Section V4-A).

GestureFlow lets a presenter control slides with hand gestures captured through a webcam. This repository contains the Sprint 1 design work (Figma screens and SRS) and the Sprint 2 working web app: core features from screen → backend → database. Live AI gesture recognition comes in Sprint 3.

---

## How to run the app

**Requirements:** Python 3.10 or newer (tick *"Add python.exe to PATH"* when installing).

```bash
# 1. Open a terminal in the project folder, then install the libraries (only once)
pip install -r requirements.txt

# 2. Start the app
cd backend
python main.py
```

3. Open **http://localhost:8000** in your browser.

The SQLite database (`backend/gestureflow.db`) is created and filled with sample data automatically the first time the app starts. To reset it to the original sample data, stop the app and run `python seed.py` inside `backend`.

### Demo accounts

| Role  | Email                    | Password   |
|-------|--------------------------|------------|
| Admin | asia@gestureflow.com     | Admin@123  |
| User  | zainab@gestureflow.com   | User@123   |
| User  | hamna@gestureflow.com    | User@123   |

All other sample users also use `User@123` (`sana.mehmood@gestureflow.com` is a second admin with `Admin@123`). You can also create a new account from the **Sign up** page.

---

## Sprint 2 features

| Requirement | Where it is |
|---|---|
| **Database** — 5 related tables, 10+ records each | `users` (12), `presentations` (20), `gesture_mappings` (76), `sessions` (30), `gesture_events` (300+) — see `backend/database.py` and `backend/seed.py` |
| **Profile & roles** | View/edit profile and change password (My Profile). Log out with confirmation. Login is kept after refresh (JWT token in the browser). Two roles: **user** sees only their own data; **admin** sees everyone's data and can manage users (Manage Users page). Private pages redirect to login when not logged in; admin pages redirect normal users. |
| **Core feature 1 — Presentations** | Add, view, edit, delete presentations. Search by title/description. Filters: file type, category, status. |
| **Core feature 2 — Gesture Mappings** | Add, view, edit, delete gesture → action mappings, turn them on/off. Search by gesture/action. Filters: action, enabled/disabled. |
| **Core feature 3 — Sessions & History** | Add, view (with gesture history), edit, delete presentation sessions. Search by presentation/audience/notes. Filters: status, presentation, date range. |
| **Dashboard** | All numbers and charts are calculated live from the database (`/api/dashboard`). Admins see system-wide totals. |
| **Validation & errors** | Empty and wrong input is checked in the browser and again on the server. Clear success, error and loading messages. Every delete asks for confirmation. |

## Tech stack

- **Backend:** Python, FastAPI, SQLite, bcrypt (password hashing), JWT (login tokens)
- **Frontend:** HTML, CSS, JavaScript (no build step), served by the backend
- **Design:** Figma (see `Figma-Design/`)

## Project structure

```
backend/
  main.py            app entry point, loads all routers
  database.py        schema (5 tables) and connection
  security.py        password hashing, JWT, role checks
  seed.py            realistic sample data
  routers/
    auth.py          register, login, profile
    dashboard.py     dashboard numbers
    admin.py         user management (admin only)
    presentations.py core feature 1
    gestures.py      core feature 2
    sessions.py      core feature 3
frontend/
  login.html, register.html, dashboard.html, profile.html, admin.html
  presentations.html, gestures.html, sessions.html
  css/style.css, js/app.js
Figma-Design/        Sprint 1 UI screens
SRS/                 Software Requirements Specification
```

## Git workflow

Each core feature was built on its own branch and merged into `main` through a pull request:

| Branch | Feature | Pull request |
|---|---|---|
| `feature/presentations` | Core feature 1 — Presentations | #1 |
| `feature/gesture-mappings` | Core feature 2 — Gesture Mappings | #2 |
| `feature/sessions` | Core feature 3 — Sessions & History | #3 |

## Who did what

| Member | Roll number | Core feature owner | Other work |
|---|---|---|---|
| Asia Tahir | F2024266110 | **Presentations** — add, view, edit, delete; search; filters by type, category, status | Project setup, database & sample data, login & roles, profile, dashboard, README |
| Zainab Liaqat | F2024266291 | **Gesture Mappings** — add, view, edit, delete, on/off; search; filters by action, enabled | — |
| Hamna Rizwan | F2024266956 | **Sessions & History** — add, view (gesture history), edit, delete; search; filters by status, presentation, date range | — |

**Group:** 4 · **Section:** V4-A · **Instructor:** Sir Husnain Aslam

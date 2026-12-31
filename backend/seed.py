"""Fills the database with realistic sample data.

Run `python seed.py` to reset the database, or just start the app:
it seeds automatically the first time when the database is empty.
"""
import random
from datetime import date, datetime, timedelta

from database import ACTIONS, DB_PATH, GESTURES, SCHEMA, get_conn
from security import hash_password

USERS = [
    ("Asia Tahir", "asia@gestureflow.com", "admin"),
    ("Zainab Liaqat", "zainab@gestureflow.com", "user"),
    ("Hamna Rizwan", "hamna@gestureflow.com", "user"),
    ("Ali Raza", "ali.raza@gestureflow.com", "user"),
    ("Fatima Noor", "fatima.noor@gestureflow.com", "user"),
    ("Usman Khalid", "usman.khalid@gestureflow.com", "user"),
    ("Ayesha Siddiqui", "ayesha.s@gestureflow.com", "user"),
    ("Hassan Javed", "hassan.javed@gestureflow.com", "user"),
    ("Maryam Iqbal", "maryam.iqbal@gestureflow.com", "user"),
    ("Bilal Ahmed", "bilal.ahmed@gestureflow.com", "user"),
    ("Sana Mehmood", "sana.mehmood@gestureflow.com", "admin"),
    ("Hamza Farooq", "hamza.farooq@gestureflow.com", "user"),
]

PRESENTATIONS = [
    # (owner index, title, description, type, category, slides, status)
    (1, "OS Lab – Threads & Queues", "Producer–consumer demo with Python threads", "PPTX", "Lab", 18, "Ready"),
    (1, "Semaphores Explained", "Binary and counting semaphores with examples", "PDF", "Lecture", 24, "Ready"),
    (1, "DBMS Final Review", "Normalization, joins and transactions recap", "PPTX", "Lecture", 32, "Draft"),
    (1, "FYP Idea Pitch", "Three final-year project ideas for supervisor", "PPTX", "Project", 10, "Archived"),
    (2, "Computer Networks – TCP/IP", "Layers, handshakes and congestion control", "PDF", "Lecture", 21, "Ready"),
    (2, "AI Project Proposal", "Gesture recognition proposal with MediaPipe", "PPTX", "Project", 12, "Ready"),
    (2, "CPU Scheduling Algorithms", "FCFS, SJF, Round Robin with Gantt charts", "PPTX", "Lecture", 26, "Draft"),
    (0, "GestureFlow Sprint 1 Demo", "Figma screens and SRS walkthrough", "PDF", "Project", 14, "Ready"),
    (0, "Deadlocks & Banker's Algorithm", "Conditions, prevention and avoidance", "PPTX", "Lecture", 22, "Ready"),
    (3, "Software Eng. – SRS Basics", "Writing functional and non-functional requirements", "PDF", "Seminar", 15, "Ready"),
    (3, "Agile & Scrum Workshop", "Sprints, stand-ups and retrospectives", "PPTX", "Seminar", 19, "Draft"),
    (4, "Memory Management", "Paging, segmentation and virtual memory", "PPTX", "Lecture", 28, "Ready"),
    (4, "Linux Commands Lab", "Hands-on terminal commands for beginners", "PDF", "Lab", 16, "Ready"),
    (5, "Cyber Security Awareness", "Phishing, passwords and safe browsing", "PPTX", "Seminar", 20, "Ready"),
    (6, "Data Structures – Trees", "BST, AVL and traversal methods", "PDF", "Lecture", 30, "Archived"),
    (7, "Cloud Computing Intro", "IaaS, PaaS, SaaS with real examples", "PPTX", "Seminar", 17, "Ready"),
    (8, "Web Dev Bootcamp Day 1", "HTML, CSS and responsive layout", "PPTX", "Lab", 25, "Draft"),
    (9, "Business Plan Pitch", "Startup idea for campus food delivery", "PDF", "Project", 11, "Ready"),
    (10, "Faculty Orientation 2026", "Lab rules and semester schedule", "PPTX", "Other", 9, "Ready"),
    (11, "Machine Learning Basics", "Supervised vs unsupervised learning", "PPTX", "Lecture", 27, "Ready"),
]

DEFAULT_MAPPINGS = [
    ("Open palm", "Start presentation", 75, 1),
    ("Swipe right", "Next slide", 75, 1),
    ("Swipe left", "Previous slide", 75, 1),
    ("Thumbs up", "Start / stop timer", 80, 1),
    ("Closed fist", "Pause presentation", 80, 1),
    ("Victory sign", "End presentation", 85, 0),
]

AUDIENCES = ["OS Lab V4-A", "DBMS class", "FYP committee", "Seminar hall", "Study group",
             "Department faculty", "Networks class", "Workshop participants", "Supervisor meeting"]
NOTES = ["Went smoothly, swipe gestures worked well.", "Lighting was low, a few gestures missed.",
         "Practice run before the real presentation.", "Audience asked many questions on slide 8.",
         "Timer gesture was very useful.", "Need to slow down on the diagram slides.", ""]


def seed():
    random.seed(42)
    if DB_PATH.exists():
        DB_PATH.unlink()
    conn = get_conn()
    conn.executescript(SCHEMA)

    user_ids = []
    for i, (name, email, role) in enumerate(USERS):
        pw = "Admin@123" if role == "admin" else "User@123"
        created = (datetime(2026, 11, 1) + timedelta(days=i * 3)).strftime("%Y-%m-%d %H:%M:%S")
        cur = conn.execute("INSERT INTO users (full_name, email, password_hash, role, created_at) VALUES (?,?,?,?,?)",
                           (name, email, hash_password(pw), role, created))
        user_ids.append(cur.lastrowid)

    pres_ids = []
    for k, (owner, title, desc, ftype, cat, slides, status) in enumerate(PRESENTATIONS):
        created = (datetime(2026, 11, 20) + timedelta(days=k, hours=k % 7)).strftime("%Y-%m-%d %H:%M:%S")
        cur = conn.execute("""INSERT INTO presentations (user_id, title, description, file_type, category,
                              slide_count, status, created_at, updated_at) VALUES (?,?,?,?,?,?,?,?,?)""",
                           (user_ids[owner], title, desc, ftype, cat, slides, status, created, created))
        pres_ids.append((cur.lastrowid, user_ids[owner]))

    for uid in user_ids:
        for g, a, s, en in DEFAULT_MAPPINGS:
            conn.execute("INSERT INTO gesture_mappings (user_id, gesture_name, action, sensitivity, is_enabled) VALUES (?,?,?,?,?)",
                         (uid, g, a, s, en))
    # a few custom mappings so the data is not identical for everyone
    for uid, g, a in [(user_ids[1], "Pointing up", "Toggle laser pointer"), (user_ids[1], "OK sign", "Black screen"),
                      (user_ids[2], "Pointing up", "Toggle laser pointer"), (user_ids[0], "OK sign", "Black screen")]:
        conn.execute("INSERT INTO gesture_mappings (user_id, gesture_name, action, sensitivity) VALUES (?,?,?,?)",
                     (uid, g, a, 70))

    today = date(2026, 12, 31)
    session_ids = []
    for n in range(30):
        pid, uid = pres_ids[n % len(pres_ids)] if n < 20 else random.choice(pres_ids[:7])
        d = today - timedelta(days=random.randint(-10, 150))
        status = "Planned" if d > today else random.choice(["Completed"] * 5 + ["Cancelled"])
        cur = conn.execute("""INSERT INTO sessions (user_id, presentation_id, session_date, duration_minutes,
                              audience, status, notes) VALUES (?,?,?,?,?,?,?)""",
                           (uid, pid, d.isoformat(), random.randint(8, 45), random.choice(AUDIENCES), status,
                            random.choice(NOTES) if status != "Planned" else "Upcoming session"))
        if status == "Completed":
            session_ids.append((cur.lastrowid, d))

    weights = [2, 10, 7, 3, 2, 1, 1, 1]
    for sid, d in session_ids:
        for _ in range(random.randint(8, 20)):
            g = random.choices(GESTURES, weights)[0]
            a = dict((x[0], x[1]) for x in DEFAULT_MAPPINGS).get(g, "Toggle laser pointer")
            conf = round(random.triangular(0.6, 0.99, 0.94), 2)
            ts = datetime.combine(d, datetime.min.time()) + timedelta(hours=10, seconds=random.randint(0, 2400))
            conn.execute("INSERT INTO gesture_events (session_id, gesture_name, action, confidence, was_executed, created_at) VALUES (?,?,?,?,?,?)",
                         (sid, g, a, conf, 1 if conf >= 0.75 else 0, ts.strftime("%Y-%m-%d %H:%M:%S")))

    conn.commit()
    counts = {t: conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
              for t in ["users", "presentations", "gesture_mappings", "sessions", "gesture_events"]}
    conn.close()
    print("Database seeded:", counts)


if __name__ == "__main__":
    seed()


import sqlite3
import os
import datetime as dt
import numpy as np
import openpyxl

import config


def get_connection():
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """Create all tables if they don't already exist. Safe to call every startup."""
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            roll_no TEXT UNIQUE,
            name TEXT NOT NULL,
            father_name TEXT,
            gender TEXT,
            dob TEXT,
            phone TEXT,
            email TEXT,
            address TEXT
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS known_faces (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER REFERENCES students(id) ON DELETE SET NULL,
            display_name TEXT NOT NULL,
            encoding BLOB NOT NULL,
            photo_path TEXT,
            date_added TEXT NOT NULL
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS unknown_faces (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            encoding BLOB NOT NULL,
            photo_path TEXT,
            captured_at TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending'  -- pending | named | discarded
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS attendance_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            known_face_id INTEGER REFERENCES known_faces(id) ON DELETE SET NULL,
            name TEXT NOT NULL,
            timestamp TEXT NOT NULL,
            confidence REAL
        )
    """)

    conn.commit()
    conn.close()


# --------------------------------------------------------------------
# Students (imported from the Excel biodata sheet)
# --------------------------------------------------------------------

# Maps our column names -> the header text used in the biodata workbook.
# Matching is case-insensitive and ignores a trailing period, so
# "Roll No." / "roll no" / "ROLL NO" all match the same field.
_EXCEL_HEADER_MAP = {
    "name": "Student Name",
    "roll_no": "Roll No.",
    "father_name": "Father Name",
    "gender": "Gender",
    "dob": "Date of Birth",
    "phone": "Phone Number",
    "email": "Email",
    "address": "Mailing Address",
}

# A header row must contain at least these two to be recognized -
# they're the two fields every roster needs.
_REQUIRED_ANCHOR_KEYS = ("name", "roll_no")

_STUDENT_COLUMNS = ["roll_no", "name", "father_name", "gender", "dob", "phone", "email", "address"]


def _norm_header(text):
    if text is None:
        return ""
    return str(text).strip().lower().rstrip(".")


def _clean(value):
    if value is None:
        return None
    if isinstance(value, str):
        value = value.strip()
        return value if value and value.lower() != "no data available" else None
    if isinstance(value, dt.datetime):
        return value.strftime("%Y-%m-%d")
    return value


def import_students_from_excel(path=None):
    """
    Reads the student biodata workbook and upserts every row into the
    `students` table, matched on roll number. Only the columns listed in
    _EXCEL_HEADER_MAP are read - any extra columns in the sheet (CNIC,
    SSC marks, etc.) are simply ignored, so you don't need to strip your
    workbook down before importing it.

    Returns (added, updated).
    """
    path = path or config.EXCEL_PATH
    if not os.path.exists(path):
        raise FileNotFoundError(f"Biodata workbook not found: {path}")

    wb = openpyxl.load_workbook(path, data_only=True)
    ws = wb.worksheets[0]

    wanted_norm = {key: _norm_header(text) for key, text in _EXCEL_HEADER_MAP.items()}

    # Find the header row: the first row (within the first 20) whose cells
    # contain both "Student Name" and "Roll No." (case-insensitive).
    header_row_idx = None
    headers = {}
    for row in ws.iter_rows(min_row=1, max_row=20):
        row_norms = {_norm_header(c.value): c.column for c in row if c.value}
        anchors_present = all(wanted_norm[k] in row_norms for k in _REQUIRED_ANCHOR_KEYS)
        if anchors_present:
            header_row_idx = row[0].row
            headers = row_norms
            break

    if header_row_idx is None:
        raise ValueError(
            "Could not find a header row containing both 'Student Name' and 'Roll No.' "
            "in the first 20 rows. Check the column headers in your workbook match "
            "what's described in the README."
        )

    field_cols = {key: headers.get(wanted_norm[key]) for key in _EXCEL_HEADER_MAP}

    conn = get_connection()
    cur = conn.cursor()
    added, updated = 0, 0

    for row_idx in range(header_row_idx + 1, ws.max_row + 1):
        name_col = field_cols.get("name")
        name = _clean(ws.cell(row=row_idx, column=name_col).value) if name_col else None
        if not name:
            continue  # blank row -> end of data (or a gap); skip and keep scanning

        record = {"name": name}
        for key, col_idx in field_cols.items():
            if key == "name":
                continue
            record[key] = _clean(ws.cell(row=row_idx, column=col_idx).value) if col_idx else None

        cur.execute("SELECT id FROM students WHERE roll_no = ?", (record.get("roll_no"),))
        existing = cur.fetchone()
        values = [record.get(c) for c in _STUDENT_COLUMNS]

        if existing:
            set_clause = ", ".join(f"{c} = ?" for c in _STUDENT_COLUMNS)
            cur.execute(f"UPDATE students SET {set_clause} WHERE id = ?", values + [existing["id"]])
            updated += 1
        else:
            placeholders = ", ".join("?" for _ in _STUDENT_COLUMNS)
            cur.execute(
                f"INSERT INTO students ({', '.join(_STUDENT_COLUMNS)}) VALUES ({placeholders})", values
            )
            added += 1

    conn.commit()
    conn.close()
    return added, updated


def get_all_students():
    conn = get_connection()
    rows = conn.execute("SELECT * FROM students ORDER BY name").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_student_by_id(student_id):
    conn = get_connection()
    row = conn.execute("SELECT * FROM students WHERE id = ?", (student_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def search_students(query):
    """Case-insensitive search over name and roll number, for autocomplete."""
    conn = get_connection()
    like = f"%{query.strip()}%"
    rows = conn.execute(
        "SELECT * FROM students WHERE name LIKE ? OR roll_no LIKE ? ORDER BY name",
        (like, like),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def student_count():
    conn = get_connection()
    n = conn.execute("SELECT COUNT(*) AS n FROM students").fetchone()["n"]
    conn.close()
    return n


# --------------------------------------------------------------------
# Known faces (people the system can recognize)
# --------------------------------------------------------------------

def add_known_face(display_name, encoding, student_id=None, photo_path=None):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """INSERT INTO known_faces (student_id, display_name, encoding, photo_path, date_added)
           VALUES (?, ?, ?, ?, ?)""",
        (student_id, display_name, encoding.astype(np.float64).tobytes(), photo_path,
         dt.datetime.now().isoformat(timespec="seconds")),
    )
    conn.commit()
    new_id = cur.lastrowid
    conn.close()
    return new_id


def get_all_known_faces():
    """Returns a list of dicts with a decoded numpy `encoding` array, ready for comparison."""
    conn = get_connection()
    rows = conn.execute("SELECT * FROM known_faces").fetchall()
    conn.close()
    result = []
    for r in rows:
        d = dict(r)
        d["encoding"] = np.frombuffer(d["encoding"], dtype=np.float64)
        result.append(d)
    return result


def get_known_face(known_face_id):
    conn = get_connection()
    row = conn.execute("SELECT * FROM known_faces WHERE id = ?", (known_face_id,)).fetchone()
    conn.close()
    if not row:
        return None
    d = dict(row)
    d["encoding"] = np.frombuffer(d["encoding"], dtype=np.float64)
    return d


def delete_known_face(known_face_id):
    conn = get_connection()
    conn.execute("DELETE FROM known_faces WHERE id = ?", (known_face_id,))
    conn.commit()
    conn.close()


# --------------------------------------------------------------------
# Unknown faces (pending review queue)
# --------------------------------------------------------------------

def add_unknown_face(encoding, photo_path=None):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO unknown_faces (encoding, photo_path, captured_at, status) VALUES (?, ?, ?, 'pending')",
        (encoding.astype(np.float64).tobytes(), photo_path, dt.datetime.now().isoformat(timespec="seconds")),
    )
    conn.commit()
    new_id = cur.lastrowid
    conn.close()
    return new_id


def get_pending_unknown_faces():
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM unknown_faces WHERE status = 'pending' ORDER BY captured_at DESC"
    ).fetchall()
    conn.close()
    result = []
    for r in rows:
        d = dict(r)
        d["encoding"] = np.frombuffer(d["encoding"], dtype=np.float64)
        result.append(d)
    return result


def resolve_unknown_face(unknown_id, display_name, student_id=None):
    """Name a pending unknown face: moves its encoding into known_faces and marks it resolved."""
    conn = get_connection()
    row = conn.execute("SELECT * FROM unknown_faces WHERE id = ?", (unknown_id,)).fetchone()
    if not row:
        conn.close()
        raise ValueError("Unknown face not found")

    encoding = np.frombuffer(row["encoding"], dtype=np.float64)
    known_id = add_known_face(display_name, encoding, student_id=student_id, photo_path=row["photo_path"])

    conn.execute("UPDATE unknown_faces SET status = 'named' WHERE id = ?", (unknown_id,))
    conn.commit()
    conn.close()
    return known_id


def discard_unknown_face(unknown_id):
    conn = get_connection()
    conn.execute("UPDATE unknown_faces SET status = 'discarded' WHERE id = ?", (unknown_id,))
    conn.commit()
    conn.close()


def recent_unknown_encodings(since_seconds):
    """Encodings captured within the last N seconds, used to avoid queuing near-duplicates."""
    conn = get_connection()
    cutoff = (dt.datetime.now() - dt.timedelta(seconds=since_seconds)).isoformat(timespec="seconds")
    rows = conn.execute(
        "SELECT encoding FROM unknown_faces WHERE captured_at >= ? AND status = 'pending'",
        (cutoff,),
    ).fetchall()
    conn.close()
    return [np.frombuffer(r["encoding"], dtype=np.float64) for r in rows]


# --------------------------------------------------------------------
# Attendance log
# --------------------------------------------------------------------

def log_attendance(known_face_id, name, confidence):
    conn = get_connection()
    conn.execute(
        "INSERT INTO attendance_log (known_face_id, name, timestamp, confidence) VALUES (?, ?, ?, ?)",
        (known_face_id, name, dt.datetime.now().isoformat(timespec="seconds"), confidence),
    )
    conn.commit()
    conn.close()


def last_logged_at(known_face_id):
    conn = get_connection()
    row = conn.execute(
        "SELECT timestamp FROM attendance_log WHERE known_face_id = ? ORDER BY timestamp DESC LIMIT 1",
        (known_face_id,),
    ).fetchone()
    conn.close()
    if not row:
        return None
    return dt.datetime.fromisoformat(row["timestamp"])


def get_logs(date_filter=None):
    """date_filter: 'YYYY-MM-DD' string, or None for all logs."""
    conn = get_connection()
    if date_filter:
        rows = conn.execute(
            "SELECT * FROM attendance_log WHERE timestamp LIKE ? ORDER BY timestamp DESC",
            (f"{date_filter}%",),
        ).fetchall()
    else:
        rows = conn.execute("SELECT * FROM attendance_log ORDER BY timestamp DESC").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_logs_with_roll(date_filter=None):
    """
    Attendance logs joined with the student's roll number, for exporting an
    attendance sheet. date_filter: 'YYYY-MM-DD' string, or None for all logs.
    """
    conn = get_connection()
    query = """
        SELECT a.name AS name, a.timestamp AS timestamp, a.confidence AS confidence,
               s.roll_no AS roll_no
        FROM attendance_log a
        LEFT JOIN known_faces k ON a.known_face_id = k.id
        LEFT JOIN students s ON k.student_id = s.id
    """
    params = ()
    if date_filter:
        query += " WHERE a.timestamp LIKE ?"
        params = (f"{date_filter}%",)
    query += " ORDER BY a.timestamp DESC"
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]

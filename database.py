"""
SoilCare Portal — SQLite Database Layer
Handles automatic database initialization, table schema creation, and
parameterized CRUD operations for Farmers, Admins, Appointments, and Soil_Reports.
"""

from __future__ import annotations

import os
import secrets
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Any, Iterator

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "soilcare.db"
REPORTS_DIR = BASE_DIR / "reports"

APPOINTMENT_STATUSES: tuple[str, ...] = (
    "Pending",
    "Approved",
    "Rejected",
    "Sample Submitted",
    "Testing in Progress",
    "Completed",
)

SOIL_TYPES: tuple[str, ...] = (
    "Alluvial Soil",
    "Black (Regur) Soil",
    "Red Soil",
    "Laterite Soil",
    "Sandy / Desert Soil",
    "Clay Soil",
    "Loamy Soil",
    "Peaty / Marshy Soil",
    "Other",
)

TESTING_LABS: tuple[str, ...] = (
    "District Soil Testing Laboratory",
    "Krishi Vigyan Kendra (KVK) Soil Lab",
    "State Agriculture University Soil Lab",
    "Regional Soil Health Center",
    "Block Agri-Clinic Soil Lab",
)

TIME_SLOTS: tuple[str, ...] = (
    "09:00 AM - 11:00 AM",
    "11:00 AM - 01:00 PM",
    "02:00 PM - 04:00 PM",
    "04:00 PM - 05:30 PM",
)


def _resolve_db_path(db_path: Path | str | None = None) -> Path:
    """Resolve the active SQLite database path."""
    return Path(db_path) if db_path is not None else DB_PATH


@contextmanager
def get_connection(db_path: Path | str | None = None) -> Iterator[sqlite3.Connection]:
    """Yield a configured SQLite connection with foreign keys enabled."""
    target = _resolve_db_path(db_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(target), timeout=30.0, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA foreign_keys = ON;")
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: Path | str | None = None) -> None:
    """Create database tables, indexes, and the reports storage folder if missing."""
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    with get_connection(db_path) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS Farmers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                farmer_code TEXT UNIQUE NOT NULL,
                full_name TEXT NOT NULL,
                mobile TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                village TEXT NOT NULL,
                district TEXT NOT NULL,
                state TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS Admins (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                full_name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'admin',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS Appointments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                appointment_id TEXT UNIQUE NOT NULL,
                farmer_id INTEGER NOT NULL,
                farmer_name TEXT NOT NULL,
                mobile TEXT NOT NULL,
                farm_location TEXT NOT NULL,
                village TEXT NOT NULL,
                district TEXT NOT NULL,
                state TEXT NOT NULL,
                farm_size_acres REAL NOT NULL,
                soil_type TEXT NOT NULL,
                current_crop TEXT NOT NULL,
                preferred_lab TEXT NOT NULL,
                appointment_date TEXT NOT NULL,
                time_slot TEXT NOT NULL,
                additional_info TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'Pending' CHECK (
                    status IN (
                        'Pending',
                        'Approved',
                        'Rejected',
                        'Sample Submitted',
                        'Testing in Progress',
                        'Completed'
                    )
                ),
                admin_notes TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (farmer_id) REFERENCES Farmers(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS Soil_Reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                report_id TEXT UNIQUE NOT NULL,
                appointment_id TEXT NOT NULL,
                farmer_id INTEGER NOT NULL,
                soil_ph REAL NOT NULL,
                nitrogen REAL NOT NULL,
                phosphorus REAL NOT NULL,
                potassium REAL NOT NULL,
                organic_carbon REAL NOT NULL,
                electrical_conductivity REAL NOT NULL,
                pdf_filename TEXT NOT NULL,
                pdf_path TEXT NOT NULL,
                remarks TEXT NOT NULL DEFAULT '',
                uploaded_by INTEGER,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (appointment_id) REFERENCES Appointments(appointment_id) ON DELETE CASCADE,
                FOREIGN KEY (farmer_id) REFERENCES Farmers(id) ON DELETE CASCADE,
                FOREIGN KEY (uploaded_by) REFERENCES Admins(id) ON DELETE SET NULL
            );

            CREATE INDEX IF NOT EXISTS idx_appointments_farmer
                ON Appointments(farmer_id);
            CREATE INDEX IF NOT EXISTS idx_appointments_code
                ON Appointments(appointment_id);
            CREATE INDEX IF NOT EXISTS idx_reports_farmer
                ON Soil_Reports(farmer_id);
            CREATE INDEX IF NOT EXISTS idx_reports_appointment
                ON Soil_Reports(appointment_id);
            """
        )


def _row_to_dict(row: sqlite3.Row | None) -> dict[str, Any] | None:
    """Convert an sqlite3.Row to a plain dictionary."""
    return dict(row) if row is not None else None


def _rows_to_dicts(rows: list[sqlite3.Row]) -> list[dict[str, Any]]:
    """Convert a list of sqlite3.Row objects to dictionaries."""
    return [dict(r) for r in rows]


def _generate_code(prefix: str) -> str:
    """Build a readable unique identifier like APT-20261208-A1B2."""
    date_part = datetime.now().strftime("%Y%m%d")
    rand_part = secrets.token_hex(2).upper()
    return f"{prefix}-{date_part}-{rand_part}"


# -----------------------------------------------------------------------------
# Farmer Queries
# -----------------------------------------------------------------------------
def _generate_unique_farmer_code(conn: sqlite3.Connection) -> str:
    """Generate a unique farmer_code such as FRM-482910."""
    for _ in range(20):
        candidate = f"FRM-{secrets.randbelow(900000) + 100000}"
        existing = conn.execute(
            "SELECT 1 FROM Farmers WHERE farmer_code = ?",
            (candidate,),
        ).fetchone()
        if existing is None:
            return candidate
    raise RuntimeError("Unable to generate a unique farmer code.")


def create_farmer(
    *,
    full_name: str,
    mobile: str,
    email: str,
    password_hash: str,
    village: str,
    district: str,
    state: str,
    db_path: Path | str | None = None,
) -> dict[str, Any]:
    """Insert a new farmer record and return the created farmer dictionary."""
    with get_connection(db_path) as conn:
        farmer_code = _generate_unique_farmer_code(conn)
        cursor = conn.execute(
            """
            INSERT INTO Farmers (
                farmer_code, full_name, mobile, email, password_hash,
                village, district, state
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                farmer_code,
                full_name.strip(),
                mobile.strip(),
                email.strip().lower(),
                password_hash,
                village.strip(),
                district.strip(),
                state.strip(),
            ),
        )
        row = conn.execute(
            """
            SELECT id, farmer_code, full_name, mobile, email, village,
                   district, state, created_at
            FROM Farmers WHERE id = ?
            """,
            (cursor.lastrowid,),
        ).fetchone()
        return dict(row)


def get_farmer_by_email(
    email: str, db_path: Path | str | None = None
) -> dict[str, Any] | None:
    """Fetch a farmer record (including password_hash) by normalized email."""
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM Farmers WHERE LOWER(email) = LOWER(?)",
            (email.strip(),),
        ).fetchone()
        return _row_to_dict(row)


def get_farmer_by_mobile(
    mobile: str, db_path: Path | str | None = None
) -> dict[str, Any] | None:
    """Fetch a farmer record by mobile number."""
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM Farmers WHERE mobile = ?",
            (mobile.strip(),),
        ).fetchone()
        return _row_to_dict(row)


def get_farmer_by_id(
    farmer_id: int, db_path: Path | str | None = None
) -> dict[str, Any] | None:
    """Fetch a farmer profile (excluding password_hash) by primary key."""
    if not isinstance(farmer_id, int) or farmer_id <= 0:
        return None
    with get_connection(db_path) as conn:
        row = conn.execute(
            """
            SELECT id, farmer_code, full_name, mobile, email,
                   village, district, state, created_at
            FROM Farmers WHERE id = ?
            """,
            (farmer_id,),
        ).fetchone()
        return _row_to_dict(row)


def get_farmer_by_code(
    farmer_code: str, db_path: Path | str | None = None
) -> dict[str, Any] | None:
    """Fetch a farmer profile (excluding password_hash) by unique farmer_code."""
    clean_code = farmer_code.strip().upper()
    if not clean_code:
        return None
    with get_connection(db_path) as conn:
        row = conn.execute(
            """
            SELECT id, farmer_code, full_name, mobile, email,
                   village, district, state, created_at
            FROM Farmers WHERE UPPER(farmer_code) = ?
            """,
            (clean_code,),
        ).fetchone()
        return _row_to_dict(row)


def update_farmer_profile(
    farmer_id: int,
    *,
    full_name: str,
    mobile: str,
    village: str,
    district: str,
    state: str,
    db_path: Path | str | None = None,
) -> dict[str, Any] | None:
    """Update a farmer's editable profile fields."""
    with get_connection(db_path) as conn:
        conn.execute(
            """
            UPDATE Farmers
            SET full_name = ?, mobile = ?, village = ?, district = ?, state = ?
            WHERE id = ?
            """,
            (
                full_name.strip(),
                mobile.strip(),
                village.strip(),
                district.strip(),
                state.strip(),
                farmer_id,
            ),
        )
        row = conn.execute(
            """
            SELECT id, farmer_code, full_name, mobile, email,
                   village, district, state, created_at
            FROM Farmers WHERE id = ?
            """,
            (farmer_id,),
        ).fetchone()
        return _row_to_dict(row)


def list_all_farmers(
    search_query: str = "", db_path: Path | str | None = None
) -> list[dict[str, Any]]:
    """List registered farmers for admin view (never returns password hashes)."""
    with get_connection(db_path) as conn:
        if search_query.strip():
            like = f"%{search_query.strip()}%"
            rows = conn.execute(
                """
                SELECT id, farmer_code, full_name, mobile, email,
                       village, district, state, created_at
                FROM Farmers
                WHERE full_name LIKE ? OR farmer_code LIKE ? OR mobile LIKE ?
                   OR email LIKE ? OR district LIKE ?
                ORDER BY created_at DESC
                """,
                (like, like, like, like, like),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT id, farmer_code, full_name, mobile, email,
                       village, district, state, created_at
                FROM Farmers
                ORDER BY created_at DESC
                """
            ).fetchall()
        return _rows_to_dicts(rows)


# -----------------------------------------------------------------------------
# Admin Queries
# -----------------------------------------------------------------------------
def count_admins(db_path: Path | str | None = None) -> int:
    """Return the number of registered admin accounts."""
    with get_connection(db_path) as conn:
        row = conn.execute("SELECT COUNT(*) AS cnt FROM Admins").fetchone()
        return int(row["cnt"])


def create_admin(
    *,
    username: str,
    full_name: str,
    email: str,
    password_hash: str,
    role: str = "admin",
    db_path: Path | str | None = None,
) -> dict[str, Any]:
    """Create a new administrator account."""
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO Admins (username, full_name, email, password_hash, role)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                username.strip().lower(),
                full_name.strip(),
                email.strip().lower(),
                password_hash,
                role.strip(),
            ),
        )
        row = conn.execute(
            """
            SELECT id, username, full_name, email, role, created_at
            FROM Admins WHERE id = ?
            """,
            (cursor.lastrowid,),
        ).fetchone()
        return dict(row)


def get_admin_by_identifier(
    identifier: str, db_path: Path | str | None = None
) -> dict[str, Any] | None:
    """Fetch an admin record by username or email."""
    clean = identifier.strip().lower()
    if not clean:
        return None
    with get_connection(db_path) as conn:
        row = conn.execute(
            """
            SELECT * FROM Admins
            WHERE LOWER(username) = ? OR LOWER(email) = ?
            """,
            (clean, clean),
        ).fetchone()
        return _row_to_dict(row)


def get_admin_by_id(
    admin_id: int, db_path: Path | str | None = None
) -> dict[str, Any] | None:
    """Fetch an admin profile (excluding password_hash) by primary key."""
    if not isinstance(admin_id, int) or admin_id <= 0:
        return None
    with get_connection(db_path) as conn:
        row = conn.execute(
            """
            SELECT id, username, full_name, email, role, created_at
            FROM Admins WHERE id = ?
            """,
            (admin_id,),
        ).fetchone()
        return _row_to_dict(row)


def list_all_admins(db_path: Path | str | None = None) -> list[dict[str, Any]]:
    """List admin accounts without password hashes."""
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT id, username, full_name, email, role, created_at
            FROM Admins
            ORDER BY created_at ASC
            """
        ).fetchall()
        return _rows_to_dicts(rows)


# -----------------------------------------------------------------------------
# Appointment Queries
# -----------------------------------------------------------------------------
def generate_unique_appointment_id(conn: sqlite3.Connection) -> str:
    """Generate a unique appointment ID such as APT-20261208-A1B2."""
    for _ in range(25):
        candidate = _generate_code("APT")
        exists = conn.execute(
            "SELECT 1 FROM Appointments WHERE appointment_id = ?",
            (candidate,),
        ).fetchone()
        if exists is None:
            return candidate
    raise RuntimeError("Unable to generate a unique appointment ID.")


def create_appointment(
    *,
    farmer_id: int,
    farmer_name: str,
    mobile: str,
    farm_location: str,
    village: str,
    district: str,
    state: str,
    farm_size_acres: float,
    soil_type: str,
    current_crop: str,
    preferred_lab: str,
    appointment_date: str,
    time_slot: str,
    additional_info: str = "",
    db_path: Path | str | None = None,
) -> dict[str, Any]:
    """Create a new soil testing appointment and return the stored record."""
    if float(farm_size_acres) <= 0:
        raise ValueError("Farm size must be greater than 0 acres.")
    with get_connection(db_path) as conn:
        farmer_exists = conn.execute(
            "SELECT 1 FROM Farmers WHERE id = ?",
            (int(farmer_id),),
        ).fetchone()
        if farmer_exists is None:
            raise ValueError("Farmer account does not exist.")

        appt_id = generate_unique_appointment_id(conn)
        cursor = conn.execute(
            """
            INSERT INTO Appointments (
                appointment_id, farmer_id, farmer_name, mobile, farm_location,
                village, district, state, farm_size_acres, soil_type,
                current_crop, preferred_lab, appointment_date, time_slot,
                additional_info, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Pending')
            """,
            (
                appt_id,
                farmer_id,
                farmer_name.strip(),
                mobile.strip(),
                farm_location.strip(),
                village.strip(),
                district.strip(),
                state.strip(),
                float(farm_size_acres),
                soil_type.strip(),
                current_crop.strip(),
                preferred_lab.strip(),
                appointment_date.strip(),
                time_slot.strip(),
                additional_info.strip(),
            ),
        )
        row = conn.execute(
            "SELECT * FROM Appointments WHERE id = ?",
            (cursor.lastrowid,),
        ).fetchone()
        return dict(row)


def get_farmer_appointments(
    farmer_id: int,
    search_appointment_id: str = "",
    status_filter: str = "All",
    db_path: Path | str | None = None,
) -> list[dict[str, Any]]:
    """Fetch appointments owned by a specific farmer with optional search/filter."""
    if not isinstance(farmer_id, int) or farmer_id <= 0:
        return []

    clauses = ["a.farmer_id = ?"]
    params: list[Any] = [farmer_id]

    if search_appointment_id.strip():
        clauses.append("a.appointment_id LIKE ?")
        params.append(f"%{search_appointment_id.strip()}%")

    if status_filter and status_filter != "All":
        clauses.append("a.status = ?")
        params.append(status_filter)

    where_sql = " AND ".join(clauses)
    with get_connection(db_path) as conn:
        rows = conn.execute(
            f"""
            SELECT a.*,
                   (SELECT sr.report_id
                    FROM Soil_Reports sr
                    WHERE sr.appointment_id = a.appointment_id
                    ORDER BY sr.created_at DESC
                    LIMIT 1) AS report_id
            FROM Appointments a
            WHERE {where_sql}
            ORDER BY a.created_at DESC
            """,
            params,
        ).fetchall()
        return _rows_to_dicts(rows)


def get_appointment_by_code(
    appointment_id: str, db_path: Path | str | None = None
) -> dict[str, Any] | None:
    """Fetch a single appointment by its unique appointment_id code."""
    clean_id = appointment_id.strip()
    if not clean_id:
        return None
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM Appointments WHERE appointment_id = ?",
            (clean_id,),
        ).fetchone()
        return _row_to_dict(row)


def get_appointment_for_farmer(
    appointment_id: str,
    farmer_id: int,
    db_path: Path | str | None = None,
) -> dict[str, Any] | None:
    """Fetch a single appointment only if it belongs to the specified farmer."""
    clean_id = appointment_id.strip()
    if not clean_id or not isinstance(farmer_id, int) or farmer_id <= 0:
        return None
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM Appointments WHERE appointment_id = ? AND farmer_id = ?",
            (clean_id, farmer_id),
        ).fetchone()
        return _row_to_dict(row)


def list_all_appointments(
    search_query: str = "",
    status_filter: str = "All",
    db_path: Path | str | None = None,
) -> list[dict[str, Any]]:
    """List appointments across all farmers for administrator management."""
    clauses = ["1=1"]
    params: list[Any] = []

    if search_query.strip():
        like = f"%{search_query.strip()}%"
        clauses.append(
            "(a.appointment_id LIKE ? OR a.farmer_name LIKE ? OR f.farmer_code LIKE ?)"
        )
        params.extend([like, like, like])

    if status_filter and status_filter != "All":
        clauses.append("a.status = ?")
        params.append(status_filter)

    where_sql = " AND ".join(clauses)
    with get_connection(db_path) as conn:
        rows = conn.execute(
            f"""
            SELECT a.*, f.farmer_code, f.email AS farmer_email
            FROM Appointments a
            JOIN Farmers f ON a.farmer_id = f.id
            WHERE {where_sql}
            ORDER BY a.created_at DESC
            """,
            params,
        ).fetchall()
        return _rows_to_dicts(rows)


def update_appointment_status(
    appointment_id: str,
    new_status: str,
    admin_notes: str = "",
    db_path: Path | str | None = None,
) -> dict[str, Any] | None:
    """Update an appointment's status and admin remarks."""
    clean_id = appointment_id.strip()
    if not clean_id:
        raise ValueError("Appointment ID is required.")
    if new_status not in APPOINTMENT_STATUSES:
        raise ValueError(f"Invalid status: {new_status}")

    with get_connection(db_path) as conn:
        conn.execute(
            """
            UPDATE Appointments
            SET status = ?, admin_notes = ?, updated_at = CURRENT_TIMESTAMP
            WHERE appointment_id = ?
            """,
            (new_status, admin_notes.strip(), clean_id),
        )
        row = conn.execute(
            "SELECT * FROM Appointments WHERE appointment_id = ?",
            (clean_id,),
        ).fetchone()
        return _row_to_dict(row)


def get_farmer_dashboard_stats(
    farmer_id: int, db_path: Path | str | None = None
) -> dict[str, int]:
    """Return summary appointment and report counts for a farmer's dashboard."""
    with get_connection(db_path) as conn:
        appt_row = conn.execute(
            """
            SELECT
                COUNT(*) AS total_appointments,
                SUM(CASE WHEN status = 'Pending' THEN 1 ELSE 0 END) AS pending_appointments,
                SUM(CASE WHEN status IN ('Approved', 'Sample Submitted', 'Testing in Progress') THEN 1 ELSE 0 END) AS active_tests,
                SUM(CASE WHEN status = 'Completed' THEN 1 ELSE 0 END) AS completed_tests
            FROM Appointments
            WHERE farmer_id = ?
            """,
            (farmer_id,),
        ).fetchone()
        report_row = conn.execute(
            "SELECT COUNT(*) AS available_reports FROM Soil_Reports WHERE farmer_id = ?",
            (farmer_id,),
        ).fetchone()

        return {
            "total_appointments": int(appt_row["total_appointments"] or 0),
            "pending_appointments": int(appt_row["pending_appointments"] or 0),
            "active_tests": int(appt_row["active_tests"] or 0),
            "completed_tests": int(appt_row["completed_tests"] or 0),
            "available_reports": int(report_row["available_reports"] or 0),
        }


# -----------------------------------------------------------------------------
# Soil Report Queries
# -----------------------------------------------------------------------------
def generate_unique_report_id(conn: sqlite3.Connection) -> str:
    """Generate a unique report ID such as RPT-20261208-C3D4."""
    for _ in range(25):
        candidate = _generate_code("RPT")
        exists = conn.execute(
            "SELECT 1 FROM Soil_Reports WHERE report_id = ?",
            (candidate,),
        ).fetchone()
        if exists is None:
            return candidate
    raise RuntimeError("Unable to generate a unique report ID.")


def generate_new_report_id(db_path: Path | str | None = None) -> str:
    """Reserve and return a fresh unique Report ID outside an existing connection."""
    with get_connection(db_path) as conn:
        return generate_unique_report_id(conn)


def create_soil_report(
    *,
    appointment_id: str,
    farmer_id: int,
    soil_ph: float,
    nitrogen: float,
    phosphorus: float,
    potassium: float,
    organic_carbon: float,
    electrical_conductivity: float,
    pdf_filename: str,
    pdf_path: str,
    remarks: str = "",
    uploaded_by: int | None = None,
    mark_completed: bool = True,
    db_path: Path | str | None = None,
    report_id: str | None = None,
) -> dict[str, Any]:
    """Insert a soil test report linked to a farmer and appointment."""
    if not (0.0 <= float(soil_ph) <= 14.0):
        raise ValueError("Soil pH must be between 0.0 and 14.0.")
    for label, val in (
        ("Nitrogen", nitrogen),
        ("Phosphorus", phosphorus),
        ("Potassium", potassium),
        ("Organic Carbon", organic_carbon),
        ("Electrical Conductivity", electrical_conductivity),
    ):
        if float(val) < 0:
            raise ValueError(f"{label} cannot be negative.")
    if not pdf_filename.strip() or not pdf_path.strip():
        raise ValueError("PDF filename and storage path are required.")

    with get_connection(db_path) as conn:
        appt = conn.execute(
            "SELECT farmer_id, status FROM Appointments WHERE appointment_id = ?",
            (appointment_id.strip(),),
        ).fetchone()
        if appt is None:
            raise ValueError("Selected appointment does not exist.")
        if int(appt["farmer_id"]) != int(farmer_id):
            raise ValueError("Appointment does not belong to the selected farmer.")

        final_report_id = report_id or generate_unique_report_id(conn)
        cursor = conn.execute(
            """
            INSERT INTO Soil_Reports (
                report_id, appointment_id, farmer_id,
                soil_ph, nitrogen, phosphorus, potassium,
                organic_carbon, electrical_conductivity,
                pdf_filename, pdf_path, remarks, uploaded_by
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                final_report_id,
                appointment_id.strip(),
                int(farmer_id),
                float(soil_ph),
                float(nitrogen),
                float(phosphorus),
                float(potassium),
                float(organic_carbon),
                float(electrical_conductivity),
                pdf_filename.strip(),
                pdf_path.strip(),
                remarks.strip(),
                uploaded_by,
            ),
        )

        if mark_completed and appt["status"] != "Completed":
            conn.execute(
                """
                UPDATE Appointments
                SET status = 'Completed', updated_at = CURRENT_TIMESTAMP
                WHERE appointment_id = ?
                """,
                (appointment_id.strip(),),
            )

        row = conn.execute(
            "SELECT * FROM Soil_Reports WHERE id = ?",
            (cursor.lastrowid,),
        ).fetchone()
        return dict(row)


def get_farmer_reports(
    farmer_id: int,
    search_query: str = "",
    db_path: Path | str | None = None,
) -> list[dict[str, Any]]:
    """Fetch soil reports belonging strictly to the specified farmer."""
    if not isinstance(farmer_id, int) or farmer_id <= 0:
        return []

    clauses = ["sr.farmer_id = ?"]
    params: list[Any] = [farmer_id]

    if search_query.strip():
        like = f"%{search_query.strip()}%"
        clauses.append("(sr.report_id LIKE ? OR sr.appointment_id LIKE ?)")
        params.extend([like, like])

    where_sql = " AND ".join(clauses)
    with get_connection(db_path) as conn:
        rows = conn.execute(
            f"""
            SELECT sr.*, a.preferred_lab, a.appointment_date, a.farm_location,
                   a.soil_type, a.current_crop
            FROM Soil_Reports sr
            JOIN Appointments a ON sr.appointment_id = a.appointment_id
            WHERE {where_sql}
            ORDER BY sr.created_at DESC
            """,
            params,
        ).fetchall()
        return _rows_to_dicts(rows)


def get_report_for_farmer(
    report_id: str,
    farmer_id: int,
    db_path: Path | str | None = None,
) -> dict[str, Any] | None:
    """Fetch a single report only if it belongs to the requesting farmer."""
    clean_id = report_id.strip()
    if not clean_id or not isinstance(farmer_id, int) or farmer_id <= 0:
        return None
    with get_connection(db_path) as conn:
        row = conn.execute(
            """
            SELECT sr.*, a.preferred_lab, a.appointment_date, a.farm_location
            FROM Soil_Reports sr
            JOIN Appointments a ON sr.appointment_id = a.appointment_id
            WHERE sr.report_id = ? AND sr.farmer_id = ?
            """,
            (clean_id, farmer_id),
        ).fetchone()
        return _row_to_dict(row)


def get_report_by_code(
    report_id: str, db_path: Path | str | None = None
) -> dict[str, Any] | None:
    """Fetch a single soil report by its unique report_id (admin lookup)."""
    clean_id = report_id.strip()
    if not clean_id:
        return None
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM Soil_Reports WHERE report_id = ?",
            (clean_id,),
        ).fetchone()
        return _row_to_dict(row)


def list_all_reports(
    search_query: str = "",
    db_path: Path | str | None = None,
) -> list[dict[str, Any]]:
    """List all uploaded soil reports with farmer and appointment metadata for admins."""
    clauses = ["1=1"]
    params: list[Any] = []

    if search_query.strip():
        like = f"%{search_query.strip()}%"
        clauses.append(
            "(sr.report_id LIKE ? OR sr.appointment_id LIKE ? OR f.full_name LIKE ? OR f.farmer_code LIKE ?)"
        )
        params.extend([like, like, like, like])

    where_sql = " AND ".join(clauses)
    with get_connection(db_path) as conn:
        rows = conn.execute(
            f"""
            SELECT sr.*, f.full_name AS farmer_name, f.farmer_code,
                   a.preferred_lab, a.appointment_date
            FROM Soil_Reports sr
            JOIN Farmers f ON sr.farmer_id = f.id
            JOIN Appointments a ON sr.appointment_id = a.appointment_id
            WHERE {where_sql}
            ORDER BY sr.created_at DESC
            """,
            params,
        ).fetchall()
        return _rows_to_dicts(rows)


def delete_soil_report(
    report_id: str, db_path: Path | str | None = None
) -> dict[str, Any] | None:
    """Delete a soil report record and return the deleted row metadata."""
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM Soil_Reports WHERE report_id = ?",
            (report_id.strip(),),
        ).fetchone()
        if row is None:
            return None
        conn.execute(
            "DELETE FROM Soil_Reports WHERE report_id = ?",
            (report_id.strip(),),
        )
        return dict(row)


def get_admin_dashboard_stats(db_path: Path | str | None = None) -> dict[str, int]:
    """Compute system-wide statistics for the administrator dashboard."""
    with get_connection(db_path) as conn:
        farmers_cnt = conn.execute("SELECT COUNT(*) AS cnt FROM Farmers").fetchone()["cnt"]
        appt_row = conn.execute(
            """
            SELECT
                COUNT(*) AS total_appointments,
                SUM(CASE WHEN status = 'Pending' THEN 1 ELSE 0 END) AS pending,
                SUM(CASE WHEN status = 'Approved' THEN 1 ELSE 0 END) AS approved,
                SUM(CASE WHEN status = 'Rejected' THEN 1 ELSE 0 END) AS rejected,
                SUM(CASE WHEN status IN ('Sample Submitted', 'Testing in Progress') THEN 1 ELSE 0 END) AS in_testing,
                SUM(CASE WHEN status = 'Completed' THEN 1 ELSE 0 END) AS completed
            FROM Appointments
            """
        ).fetchone()
        reports_cnt = conn.execute("SELECT COUNT(*) AS cnt FROM Soil_Reports").fetchone()["cnt"]

        return {
            "total_farmers": int(farmers_cnt or 0),
            "total_appointments": int(appt_row["total_appointments"] or 0),
            "pending": int(appt_row["pending"] or 0),
            "approved": int(appt_row["approved"] or 0),
            "rejected": int(appt_row["rejected"] or 0),
            "in_testing": int(appt_row["in_testing"] or 0),
            "completed": int(appt_row["completed"] or 0),
            "total_reports": int(reports_cnt or 0),
        }


def resolve_report_file_path(stored_path: str) -> Path:
    """Resolve a stored PDF path safely within REPORTS_DIR."""
    candidate = Path(stored_path)
    if not candidate.is_absolute():
        candidate = BASE_DIR / candidate
    return candidate.resolve()


def read_report_pdf_bytes(stored_path: str) -> bytes | None:
    """Safely read PDF bytes for a stored report if the file exists inside REPORTS_DIR."""
    resolved = resolve_report_file_path(stored_path)
    reports_root = REPORTS_DIR.resolve()
    try:
        resolved.relative_to(reports_root)
    except ValueError:
        return None
    if not resolved.is_file():
        return None
    return resolved.read_bytes()

def save_report_pdf_bytes(report_id: str, pdf_bytes: bytes) -> tuple[str, str]:
    """Save an uploaded PDF inside the reports directory."""
    if not pdf_bytes or not pdf_bytes.startswith(b"%PDF"):
        raise ValueError("Invalid PDF file.")

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    filename = f"{report_id}.pdf"
    file_path = REPORTS_DIR / filename

    file_path.write_bytes(pdf_bytes)

    relative_path = str(file_path.relative_to(BASE_DIR))
    return filename, relative_path


def delete_report_pdf_file(stored_path: str) -> bool:
    """Safely delete a stored PDF from the reports directory."""
    resolved = resolve_report_file_path(stored_path)
    reports_root = REPORTS_DIR.resolve()

    try:
        resolved.relative_to(reports_root)
    except ValueError:
        return False

    try:
        if resolved.is_file():
            resolved.unlink()
            return True
    except OSError:
        return False

    return False


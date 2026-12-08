"""
SoilCare Portal — Authentication, Validation & Security Helpers
Provides PBKDF2-HMAC-SHA256 password hashing, input validation, PDF verification,
role-based session management, and secure first-admin bootstrapping.
"""

from __future__ import annotations

import hashlib
import hmac
import os
import re
import sqlite3
from datetime import date
from pathlib import Path
from typing import Any

import streamlit as st

import database as db

PBKDF2_ITERATIONS = 260_000
MAX_PDF_BYTES = 10 * 1024 * 1024  # 10 MB

EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")
USERNAME_REGEX = re.compile(r"^[A-Za-z0-9_.-]{3,32}$")


# -----------------------------------------------------------------------------
# Password Hashing
# -----------------------------------------------------------------------------
def hash_password(password: str) -> str:
    """Hash a plaintext password using PBKDF2-HMAC-SHA256 with a random 16-byte salt."""
    salt = os.urandom(16)
    dk = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        PBKDF2_ITERATIONS,
    )
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt.hex()}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a plaintext password against a stored PBKDF2 hash in constant time."""
    if not password or not stored_hash:
        return False
    try:
        algorithm, iter_str, salt_hex, hash_hex = stored_hash.split("$", 3)
        if algorithm != "pbkdf2_sha256":
            return False
        iterations = int(iter_str)
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(hash_hex)
    except (ValueError, TypeError):
        return False

    candidate = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        iterations,
    )
    return hmac.compare_digest(candidate, expected)


# -----------------------------------------------------------------------------
# Input Validation Helpers
# -----------------------------------------------------------------------------
def normalize_mobile(mobile: str) -> str:
    """Strip spaces, hyphens, and leading +91/0 formatting from a mobile number."""
    digits = re.sub(r"[\s\-()]", "", mobile.strip())
    if digits.startswith("+91") and len(digits) == 13:
        digits = digits[3:]
    elif digits.startswith("91") and len(digits) == 12:
        digits = digits[2:]
    elif digits.startswith("0") and len(digits) == 11:
        digits = digits[1:]
    return digits


def validate_mobile(mobile: str) -> tuple[bool, str]:
    """Validate that a mobile number contains exactly 10 digits."""
    cleaned = normalize_mobile(mobile)
    if not re.fullmatch(r"\d{10}", cleaned):
        return False, "Please enter a valid 10-digit mobile number."
    return True, cleaned


def validate_email(email: str) -> tuple[bool, str]:
    """Validate and normalize an email address."""
    cleaned = email.strip().lower()
    if not cleaned or not EMAIL_REGEX.fullmatch(cleaned):
        return False, "Please enter a valid email address."
    return True, cleaned


def validate_password_strength(password: str) -> tuple[bool, str]:
    """Enforce a beginner-friendly minimum password policy (8+ chars, letter + digit)."""
    if len(password) < 8:
        return False, "Password must be at least 8 characters long."
    if not re.search(r"[A-Za-z]", password) or not re.search(r"\d", password):
        return False, "Password must contain at least one letter and one number."
    return True, ""


def validate_pdf_upload(
    filename: str,
    file_bytes: bytes,
    max_bytes: int = MAX_PDF_BYTES,
) -> tuple[bool, str]:
    """Validate that an uploaded file is a genuine, non-empty PDF within size limits."""
    if not filename or not filename.strip().lower().endswith(".pdf"):
        return False, "Only PDF files (.pdf) are allowed."
    if not file_bytes:
        return False, "The uploaded PDF file is empty."
    if len(file_bytes) > max_bytes:
        return False, f"PDF file exceeds the maximum allowed size of {max_bytes // (1024 * 1024)} MB."
    if not file_bytes.lstrip().startswith(b"%PDF-"):
        return False, "Invalid PDF file content. Please upload a genuine PDF document."
    return True, ""


# -----------------------------------------------------------------------------
# Farmer Registration & Authentication
# -----------------------------------------------------------------------------
def register_farmer(
    *,
    full_name: str,
    mobile: str,
    email: str,
    password: str,
    confirm_password: str,
    village: str,
    district: str,
    state: str,
    db_path: Path | str | None = None,
) -> tuple[bool, str, dict[str, Any] | None]:
    """Validate registration details, prevent duplicates, and create a farmer account."""
    if len(full_name.strip()) < 2:
        return False, "Full name must be at least 2 characters.", None

    ok_mobile, mobile_res = validate_mobile(mobile)
    if not ok_mobile:
        return False, mobile_res, None

    ok_email, email_res = validate_email(email)
    if not ok_email:
        return False, email_res, None

    ok_pw, pw_msg = validate_password_strength(password)
    if not ok_pw:
        return False, pw_msg, None

    if password != confirm_password:
        return False, "Password and Confirm Password do not match.", None

    for label, value in (("Village", village), ("District", district), ("State", state)):
        if len(value.strip()) < 2:
            return False, f"Please enter a valid {label}.", None

    if db.get_farmer_by_email(email_res, db_path=db_path) is not None:
        return False, "An account with this email address already exists.", None

    if db.get_farmer_by_mobile(mobile_res, db_path=db_path) is not None:
        return False, "An account with this mobile number already exists.", None

    try:
        farmer = db.create_farmer(
            full_name=full_name,
            mobile=mobile_res,
            email=email_res,
            password_hash=hash_password(password),
            village=village,
            district=district,
            state=state,
            db_path=db_path,
        )
    except sqlite3.IntegrityError:
        return False, "An account with this email or mobile number already exists.", None

    return True, f"Registration successful! Your Farmer ID is {farmer['farmer_code']}.", farmer


def authenticate_farmer(
    identifier: str,
    password: str,
    db_path: Path | str | None = None,
) -> tuple[bool, str, dict[str, Any] | None]:
    """Authenticate a farmer using either email address or 10-digit mobile number."""
    clean_id = identifier.strip()
    if not clean_id or not password:
        return False, "Please enter your email/mobile number and password.", None

    farmer: dict[str, Any] | None = None
    if "@" in clean_id:
        farmer = db.get_farmer_by_email(clean_id.lower(), db_path=db_path)
    else:
        normalized = normalize_mobile(clean_id)
        farmer = db.get_farmer_by_mobile(normalized, db_path=db_path)

    if farmer is None or not verify_password(password, farmer["password_hash"]):
        return False, "Invalid email/mobile number or password.", None

    safe_farmer = {k: v for k, v in farmer.items() if k != "password_hash"}
    return True, "Login successful.", safe_farmer


# -----------------------------------------------------------------------------
# Administrator Setup & Authentication (No Hardcoded Credentials)
# -----------------------------------------------------------------------------
def _read_secret_admin_config() -> dict[str, str] | None:
    """Read optional initial admin credentials from environment variables or st.secrets."""
    env_user = os.environ.get("SOILCARE_ADMIN_USERNAME", "").strip()
    env_email = os.environ.get("SOILCARE_ADMIN_EMAIL", "").strip()
    env_pass = os.environ.get("SOILCARE_ADMIN_PASSWORD", "")
    env_name = os.environ.get("SOILCARE_ADMIN_NAME", "Portal Administrator").strip()

    if env_user and env_email and env_pass:
        return {
            "username": env_user,
            "email": env_email,
            "password": env_pass,
            "full_name": env_name or "Portal Administrator",
        }

    try:
        if "admin" in st.secrets:
            sec = st.secrets["admin"]
            s_user = str(sec.get("username", "")).strip()
            s_email = str(sec.get("email", "")).strip()
            s_pass = str(sec.get("password", ""))
            s_name = str(sec.get("full_name", "Portal Administrator")).strip()
            if s_user and s_email and s_pass:
                return {
                    "username": s_user,
                    "email": s_email,
                    "password": s_pass,
                    "full_name": s_name or "Portal Administrator",
                }
    except Exception:
        # st.secrets raises if no secrets.toml exists; ignore silently.
        pass

    return None


def bootstrap_admin_from_env_or_secrets(db_path: Path | str | None = None) -> bool:
    """
    Create the initial admin ONLY if no admin exists yet AND explicit credentials
    were provided via environment variables or Streamlit secrets.
    Returns True if an admin was created.
    """
    if db.count_admins(db_path=db_path) > 0:
        return False

    cfg = _read_secret_admin_config()
    if cfg is None:
        return False

    ok, _, _ = register_admin(
        username=cfg["username"],
        full_name=cfg["full_name"],
        email=cfg["email"],
        password=cfg["password"],
        confirm_password=cfg["password"],
        allow_only_when_empty=True,
        db_path=db_path,
    )
    return ok


def register_admin(
    *,
    username: str,
    full_name: str,
    email: str,
    password: str,
    confirm_password: str,
    allow_only_when_empty: bool = False,
    db_path: Path | str | None = None,
) -> tuple[bool, str, dict[str, Any] | None]:
    """Validate and create an administrator account."""
    if allow_only_when_empty and db.count_admins(db_path=db_path) > 0:
        return False, "An administrator account already exists.", None

    clean_username = username.strip().lower()
    if not USERNAME_REGEX.fullmatch(clean_username):
        return (
            False,
            "Username must be 3-32 characters (letters, numbers, dot, underscore, hyphen).",
            None,
        )

    if len(full_name.strip()) < 2:
        return False, "Full name must be at least 2 characters.", None

    ok_email, email_res = validate_email(email)
    if not ok_email:
        return False, email_res, None

    ok_pw, pw_msg = validate_password_strength(password)
    if not ok_pw:
        return False, pw_msg, None

    if password != confirm_password:
        return False, "Password and Confirm Password do not match.", None

    if db.get_admin_by_identifier(clean_username, db_path=db_path) is not None:
        return False, "An administrator with this username already exists.", None

    if db.get_admin_by_identifier(email_res, db_path=db_path) is not None:
        return False, "An administrator with this email already exists.", None

    try:
        admin = db.create_admin(
            username=clean_username,
            full_name=full_name,
            email=email_res,
            password_hash=hash_password(password),
            db_path=db_path,
        )
    except sqlite3.IntegrityError:
        return False, "Administrator username or email already exists.", None

    return True, f"Administrator account '{admin['username']}' created successfully.", admin


def authenticate_admin(
    identifier: str,
    password: str,
    db_path: Path | str | None = None,
) -> tuple[bool, str, dict[str, Any] | None]:
    """Authenticate an administrator by username or email."""
    clean_id = identifier.strip().lower()
    if not clean_id or not password:
        return False, "Please enter your admin username/email and password.", None

    admin = db.get_admin_by_identifier(clean_id, db_path=db_path)
    if admin is None or not verify_password(password, admin["password_hash"]):
        return False, "Invalid administrator credentials.", None

    safe_admin = {k: v for k, v in admin.items() if k != "password_hash"}
    return True, "Administrator login successful.", safe_admin


# -----------------------------------------------------------------------------
# Appointment Validation Helper
# -----------------------------------------------------------------------------
def validate_appointment_inputs(
    *,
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
    appointment_date: date,
    time_slot: str,
) -> tuple[bool, str]:
    """Validate all soil testing appointment fields before database insertion."""
    required_texts = (
        ("Farmer Name", farmer_name),
        ("Farm Location", farm_location),
        ("Village", village),
        ("District", district),
        ("State", state),
        ("Soil Type", soil_type),
        ("Crop Currently Grown", current_crop),
        ("Preferred Testing Laboratory", preferred_lab),
        ("Preferred Time Slot", time_slot),
    )
    for label, val in required_texts:
        if not val or not val.strip():
            return False, f"{label} is required."

    ok_mobile, mobile_msg = validate_mobile(mobile)
    if not ok_mobile:
        return False, mobile_msg

    if farm_size_acres <= 0:
        return False, "Farm Size must be greater than 0 acres."

    if appointment_date < date.today():
        return False, "Appointment date cannot be in the past."

    return True, ""


# -----------------------------------------------------------------------------
# Streamlit Session State Management & Role Guards
# -----------------------------------------------------------------------------
def init_auth_session() -> None:
    """Initialize authentication keys in st.session_state."""
    defaults = {
        "auth_role": None,        # None | "farmer" | "admin"
        "user_id": None,
        "user_name": None,
        "user_email": None,
        "farmer_code": None,
        "admin_username": None,
        "post_login_target": None,
        "home_auth_panel": None,  # None | "farmer_login" | "farmer_register" | "admin_login"
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val


def login_farmer_session(farmer: dict[str, Any]) -> None:
    """Populate session state for an authenticated farmer."""
    st.session_state["auth_role"] = "farmer"
    st.session_state["user_id"] = int(farmer["id"])
    st.session_state["user_name"] = farmer["full_name"]
    st.session_state["user_email"] = farmer["email"]
    st.session_state["farmer_code"] = farmer["farmer_code"]
    st.session_state["admin_username"] = None
    st.session_state["home_auth_panel"] = None


def login_admin_session(admin: dict[str, Any]) -> None:
    """Populate session state for an authenticated administrator."""
    st.session_state["auth_role"] = "admin"
    st.session_state["user_id"] = int(admin["id"])
    st.session_state["user_name"] = admin["full_name"]
    st.session_state["user_email"] = admin["email"]
    st.session_state["farmer_code"] = None
    st.session_state["admin_username"] = admin["username"]
    st.session_state["home_auth_panel"] = None


def logout_user() -> None:
    """Clear all authentication session data safely."""
    st.session_state["auth_role"] = None
    st.session_state["user_id"] = None
    st.session_state["user_name"] = None
    st.session_state["user_email"] = None
    st.session_state["farmer_code"] = None
    st.session_state["admin_username"] = None
    st.session_state["post_login_target"] = None
    st.session_state["home_auth_panel"] = None


def is_farmer_logged_in() -> bool:
    """Return True if the current session belongs to an authenticated farmer."""
    return (
        st.session_state.get("auth_role") == "farmer"
        and st.session_state.get("user_id") is not None
    )


def is_admin_logged_in() -> bool:
    """Return True if the current session belongs to an authenticated admin."""
    return (
        st.session_state.get("auth_role") == "admin"
        and st.session_state.get("user_id") is not None
    )


def get_current_farmer() -> dict[str, Any] | None:
    """Return the fresh database profile for the currently logged-in farmer."""
    if not is_farmer_logged_in():
        return None
    return db.get_farmer_by_id(int(st.session_state["user_id"]))


def require_farmer() -> dict[str, Any]:
    """Guard farmer-only pages; stop execution if not authenticated as a farmer."""
    init_auth_session()
    farmer = get_current_farmer()
    if farmer is None:
        st.warning("🌾 Please log in as a Farmer to access this page.")
        if st.button("🏠 Go to Homepage & Farmer Login", type="primary"):
            st.session_state["home_auth_panel"] = "farmer_login"
            st.switch_page("app.py")
        st.stop()
    return farmer


def require_admin() -> dict[str, Any]:
    """Guard admin-only pages; stop execution if not authenticated as an admin."""
    init_auth_session()
    if not is_admin_logged_in():
        st.error("🔒 Administrator access required. Ordinary farmers cannot access admin tools.")
        if st.button("🔑 Go to Admin Login", type="primary"):
            st.switch_page("pages/admin_dashboard.py")
        st.stop()
    admin = db.get_admin_by_identifier(str(st.session_state.get("admin_username", "")))
    if admin is None:
        logout_user()
        st.error("Administrator session expired. Please log in again.")
        st.stop()
    return {k: v for k, v in admin.items() if k != "password_hash"}

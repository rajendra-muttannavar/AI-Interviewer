"""Account storage and Streamlit authentication screens."""

import hashlib
import hmac
import re
import secrets
import sqlite3
from contextlib import closing
from pathlib import Path

import streamlit as st


AUTH_DB_PATH = Path(__file__).with_name("users.db")
PASSWORD_ITERATIONS = 600_000
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _initialize_database():
    """Create the local account table when it does not exist."""
    with closing(sqlite3.connect(AUTH_DB_PATH)) as connection:
        with connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    email TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    password_salt BLOB NOT NULL,
                    password_hash BLOB NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )


def _password_hash(password, salt):
    """Derive a slow hash so stored passwords cannot be read directly."""
    return hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, PASSWORD_ITERATIONS
    )


def register_user(name, email, password):
    """Validate and save one new account, returning its normalized email."""
    name = name.strip()
    email = email.strip().lower()
    if not name or len(name) > 80:
        raise ValueError("Enter your name (up to 80 characters).")
    if not EMAIL_PATTERN.fullmatch(email):
        raise ValueError("Enter a valid email address.")
    if len(password) < 8 or len(password) > 128:
        raise ValueError("Use a password between 8 and 128 characters.")

    salt = secrets.token_bytes(16)
    password_hash = _password_hash(password, salt)
    _initialize_database()
    try:
        with closing(sqlite3.connect(AUTH_DB_PATH)) as connection:
            with connection:
                connection.execute(
                    """
                    INSERT INTO users (email, name, password_salt, password_hash)
                    VALUES (?, ?, ?, ?)
                    """,
                    (email, name, salt, password_hash),
                )
    except sqlite3.IntegrityError as error:
        raise ValueError("An account with this email already exists.") from error
    return email


def authenticate_user(email, password):
    """Return the normalized email only when the saved password matches."""
    email = email.strip().lower()
    if not EMAIL_PATTERN.fullmatch(email) or not password or len(password) > 128:
        return None
    _initialize_database()
    with closing(sqlite3.connect(AUTH_DB_PATH)) as connection:
        row = connection.execute(
            "SELECT password_salt, password_hash FROM users WHERE email = ?",
            (email,),
        ).fetchone()
    if row is None:
        _password_hash(password, bytes(16))
        return None
    salt, expected_hash = row
    actual_hash = _password_hash(password, salt)
    return email if hmac.compare_digest(actual_hash, expected_hash) else None


def _apply_auth_styles():
    """Give the account screens the landing page's blue-and-white look."""
    st.markdown(
        """
        <style>
        [data-testid="stAppViewContainer"] {
            --text-color: #0f172a;
            --background-color: #f8fbff;
            --secondary-background-color: #fff;
            background: linear-gradient(135deg, #f3f8ff 0%, #fff 58%, #f8fbff 100%);
            color: #0f172a;
        }
        [data-testid="stMainBlockContainer"] {
            max-width: 1120px;
            padding-top: 2rem;
            padding-bottom: 3rem;
        }
        [data-testid="stHeader"] { background: transparent; }
        [data-testid="stMain"] h1,
        [data-testid="stMain"] label,
        [data-testid="stMain"] [data-testid="stWidgetLabel"] {
            color: #0f172a;
        }
        [data-testid="stMain"] [data-testid="stCaptionContainer"] {
            color: #64748b;
        }
        [data-testid="stForm"] {
            padding: 1.6rem;
            border: 1px solid #e2e8f0;
            border-radius: 18px;
            background: #fff;
            box-shadow: 0 18px 48px rgba(15, 23, 42, .08);
        }
        [data-testid="stForm"] input {
            color: #0f172a;
            background: #fff;
        }
        [data-testid="stForm"] button[kind="primary"],
        button[kind="primary"] {
            background: #2563eb;
            border-color: #2563eb;
        }
        [data-testid="stMain"] button:not([kind="primary"]) {
            color: #1e293b;
            background: #fff;
            border-color: #e2e8f0;
        }
        .auth-brand {
            display: flex;
            align-items: center;
            gap: 10px;
            color: #0f172a;
            font-size: 1.15rem;
            font-weight: 800;
        }
        .auth-brand-mark {
            display: grid;
            width: 36px;
            height: 36px;
            place-items: center;
            border-radius: 10px;
            background: #2563eb;
            box-shadow: 0 8px 20px rgba(37, 99, 235, .18);
        }
        .auth-brand-mark svg { width: 20px; height: 20px; }
        .auth-panel {
            min-height: 390px;
            padding: 2rem;
            border: 1px solid #dbeafe;
            border-radius: 20px;
            background: linear-gradient(145deg, #eff6ff, #fff 72%);
        }
        .auth-panel h2 { color: #0f172a; font-size: 1.8rem; }
        .auth-panel p, .auth-panel li { color: #475569; line-height: 1.7; }
        .auth-panel ul { padding-left: 1.2rem; }
        @media (max-width: 700px) {
            [data-testid="stForm"] { padding: 1rem; }
            .auth-panel { min-height: auto; padding: 1.5rem; }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def _show_auth_intro(is_signup):
    """Show the account page's brand and matching feature panel."""
    title = "Create a stronger first impression." if is_signup else "Your next interview starts here."
    detail = (
        "Create your free account to begin personalized interview practice."
        if is_signup
        else "Sign in to continue practicing with questions tailored to your role and resume."
    )
    st.markdown(
        """
        <div class="auth-brand">
            <span class="auth-brand-mark">
                <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
                    <path d="M7.5 7.5h9v9h-9z" stroke="white" stroke-width="1.7"/>
                    <path d="M12 3v4.5M12 16.5V21M3 12h4.5M16.5 12H21"
                          stroke="white" stroke-width="1.7" stroke-linecap="round"/>
                    <circle cx="12" cy="12" r="2" fill="white"/>
                </svg>
            </span>
            AI Interviewer
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.markdown(
        f"""
        <div class="auth-panel">
            <h2>{title}</h2>
            <p>{detail}</p>
            <ul>
                <li>Practice with personalized interview questions</li>
                <li>Choose video or text interview mode</li>
                <li>Get focused feedback and a clear next step</li>
            </ul>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _start_demo():
    """Open the interview directly in guest demo mode."""
    st.query_params.clear()
    st.query_params["view"] = "interview"
    st.query_params["demo"] = "1"
    st.rerun()


def _open_view(view):
    """Navigate to the requested account screen."""
    st.query_params.clear()
    st.query_params["view"] = view
    st.rerun()


def _enter_interview(email):
    """Save the authenticated account in this browser session."""
    st.session_state.authenticated_email = email
    st.query_params.clear()
    st.query_params["view"] = "interview"
    st.rerun()


def render_login():
    """Render the login form and validate credentials against saved accounts."""
    _apply_auth_styles()
    left, right = st.columns([1, 1], gap="large")
    with left:
        _show_auth_intro(False)
    with right:
        st.title("Welcome back")
        st.caption("Sign in to your AI Interviewer account.")
        with st.form("login_form"):
            email = st.text_input("Email address")
            password = st.text_input(
                "Password", type="password"
            )
            submitted = st.form_submit_button(
                "Log in", type="primary", use_container_width=True
            )
        if submitted:
            try:
                account_email = authenticate_user(email, password)
            except sqlite3.Error:
                st.error("Sign-in is temporarily unavailable. Please try again.")
            else:
                if account_email:
                    _enter_interview(account_email)
                st.error("The email or password is incorrect.")
        if st.button("Create an account", use_container_width=True):
            _open_view("signup")
        if st.button("Try Demo", use_container_width=True):
            _start_demo()
        if st.button("Back to home", key="login_home"):
            st.query_params.clear()
            st.rerun()


def render_signup():
    """Render the account creation form and save a new account."""
    _apply_auth_styles()
    left, right = st.columns([1, 1], gap="large")
    with left:
        _show_auth_intro(True)
    with right:
        st.title("Create your account")
        st.caption("It only takes a moment to get started.")
        with st.form("signup_form"):
            name = st.text_input("Full name")
            email = st.text_input("Email address")
            password = st.text_input(
                "Password (8+ characters)", type="password"
            )
            confirmation = st.text_input(
                "Confirm password", type="password"
            )
            submitted = st.form_submit_button(
                "Create account", type="primary", use_container_width=True
            )
        if submitted:
            if password != confirmation:
                st.error("Your passwords do not match.")
            else:
                try:
                    account_email = register_user(name, email, password)
                except ValueError as error:
                    st.error(str(error))
                except sqlite3.Error:
                    st.error("Account creation is temporarily unavailable. Please try again.")
                else:
                    _enter_interview(account_email)
        if st.button("Already have an account? Log in", use_container_width=True):
            _open_view("login")
        if st.button("Try Demo", use_container_width=True):
            _start_demo()
        if st.button("Back to home", key="signup_home"):
            st.query_params.clear()
            st.rerun()
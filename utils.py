# Small helpers shared by the app screens and API modules.
import os

import streamlit as st
from dotenv import load_dotenv
from pypdf import PdfReader


# Load key values from a local .env file when the app starts.
load_dotenv()


# Find an API key in the environment or in Streamlit deployment secrets.
def get_key(name):
    value = os.getenv(name)
    if value:
        return value
    try:
        value = st.secrets[name]
    except Exception:
        value = None
    if not value:
        raise Exception(
            "A required API key is missing. Open your .env file, "
            f"add {name}, and restart the app."
        )
    return value


# Read a PDF entirely in memory and reject scanned or unreadable files.
def read_resume(uploaded_file):
    if not uploaded_file.name.lower().endswith(".pdf"):
        raise Exception(
            "That file is not a PDF. Please upload your resume as a .pdf file."
        )
    try:
        reader = PdfReader(uploaded_file)
        if reader.is_encrypted:
            raise Exception(
                "I couldn't open this PDF. It may be damaged or "
                "password-protected. Please try another file."
            )
        parts = []
        for page in reader.pages:
            parts.append(page.extract_text() or "")
        text = "\n".join(parts).strip()
    except Exception as error:
        message = str(error)
        if "I couldn't open this PDF" in message:
            raise
        raise Exception(
            "I couldn't open this PDF. It may be damaged or "
            "password-protected. Please try another file."
        )
    if len(text) < 100:
        raise Exception(
            "I couldn't find any text in this PDF. It may be a scanned "
            "picture. Please upload a PDF where you can select and copy the text."
        )
    return text[:6000]


# Replace line breaks and repeated spaces, then limit text length.
def clean_one_line(text, max_length):
    if text is None:
        return ""
    cleaned = " ".join(str(text).split())
    return cleaned[:max_length]

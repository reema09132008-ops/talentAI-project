import os
import re

from PyPDF2 import PdfReader
from docx import Document


def extract_text(file_path):

    extension = os.path.splitext(file_path)[1].lower()

    text = ""

    if extension == ".pdf":
        reader = PdfReader(file_path)

        for page in reader.pages:
            text += page.extract_text() or ""

    elif extension == ".docx":
        document = Document(file_path)

        for paragraph in document.paragraphs:
            text += paragraph.text + "\n"

    elif extension == ".txt":
        with open(file_path, "r", encoding="utf-8", errors="ignore") as file:
            text = file.read()

    return text


def extract_email(text):
    match = re.search(
        r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
        text
    )

    return match.group(0) if match else "Not found"


def extract_phone(text):
    match = re.search(
        r"\+?\d[\d\s()-]{8,}\d",
        text
    )

    return match.group(0) if match else "Not found"


def extract_name(text):

    lines = [line.strip() for line in text.splitlines() if line.strip()]

    if lines:
        return lines[0]

    return "Not found"


def parse_resume(file_path):

    text = extract_text(file_path)

    return {
        "name": extract_name(text),
        "email": extract_email(text),
        "phone": extract_phone(text),
        "resume_text": text
    }
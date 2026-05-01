import os
import fitz
import docx


def extract_text_from_pdf(path):
    text = ""
    doc = fitz.open(path)
    for page in doc:
        text += page.get_text()
    doc.close()
    return text


def extract_text_from_docx(path):
    document = docx.Document(path)
    return "\n".join([para.text for para in document.paragraphs])


def extract_text_from_txt(path):
    with open(path, "r", encoding="utf-8", errors="ignore") as file:
        return file.read()


def extract_text(path):
    ext = os.path.splitext(path)[1].lower()

    if ext == ".pdf":
        return extract_text_from_pdf(path)
    elif ext == ".docx":
        return extract_text_from_docx(path)
    elif ext == ".txt":
        return extract_text_from_txt(path)
    else:
        raise ValueError("Unsupported file type")
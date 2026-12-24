from pathlib import Path

import pymupdf as fitz


MAX_PDF_TEXT_CHARS = 18000


def validate_pdf_upload(filename: str, content_type: str, content: bytes, max_bytes: int) -> None:
    if len(content) == 0:
        raise ValueError("The uploaded PDF is empty.")
    if len(content) > max_bytes:
        raise ValueError(f"Resume exceeds the maximum size of {max_bytes // (1024 * 1024)} MB.")
    if not filename.lower().endswith(".pdf"):
        raise ValueError("Only PDF files are accepted.")
    if content_type not in ("application/pdf", "application/x-pdf"):
        raise ValueError("The uploaded file is not a PDF.")
    if not content.startswith(b"%PDF-"):
        raise ValueError("The file signature is not a valid PDF.")


def extract_pdf_text(content: bytes) -> str:
    try:
        document = fitz.open(stream=content, filetype="pdf")
        if document.is_encrypted:
            raise ValueError("The PDF is encrypted. Upload an unlocked PDF.")
        text_parts = [page.get_text("text") for page in document]
        document.close()
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError("The PDF could not be read. It may be corrupt or damaged.") from exc

    text = "\n".join(text_parts).strip()
    if len(text) < 100:
        raise ValueError("No readable text was found. Upload a text-based PDF or an OCR-processed copy.")
    return text[:MAX_PDF_TEXT_CHARS]


def save_private_resume(session_id: str, content: bytes, storage_dir: Path) -> str:
    storage_dir.mkdir(parents=True, exist_ok=True)
    path = storage_dir / f"{session_id}.pdf"
    path.write_bytes(content)
    return str(path)

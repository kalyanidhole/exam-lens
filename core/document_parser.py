"""Bounded text extraction. Uploaded data is never written to disk."""
from io import BytesIO
from pathlib import Path
import zipfile

from config import MAX_FILE_BYTES, MAX_TEXT_CHARS
from utils.helpers import normalize_text


class DocumentError(ValueError):
    """Safe, actionable message suitable for the UI."""


def extract_text(data: bytes, filename: str) -> str:
    suffix = Path(filename).suffix.lower()
    if suffix not in {".txt", ".pdf", ".docx"}:
        raise DocumentError("Supported file types are PDF, DOCX and TXT.")
    if not data:
        raise DocumentError("The uploaded document is empty.")
    if len(data) > MAX_FILE_BYTES:
        raise DocumentError("The document exceeds the 10 MB limit.")
    try:
        if suffix == ".txt":
            try:
                text = data.decode("utf-8-sig")
            except UnicodeDecodeError:
                raise DocumentError("Save the TXT file as UTF-8 and upload it again.") from None
        elif suffix == ".pdf":
            import fitz
            with fitz.open(stream=data, filetype="pdf") as doc:
                if doc.is_encrypted:
                    raise DocumentError("Password-protected PDFs are not supported. Upload an unlocked copy.")
                if len(doc) > 100:
                    raise DocumentError("PDFs are limited to 100 pages.")
                parts, count = [], 0
                for page in doc:
                    part = page.get_text(sort=True)
                    count += len(part)
                    if count > MAX_TEXT_CHARS:
                        raise DocumentError("Extracted text exceeds the 200,000-character limit.")
                    parts.append(part)
                text = "\n".join(parts)
        else:
            with zipfile.ZipFile(BytesIO(data)) as archive:
                if sum(x.file_size for x in archive.infolist()) > 30 * 1024 * 1024:
                    raise DocumentError("The expanded DOCX exceeds the 30 MB safety limit.")
            from docx import Document
            from docx.oxml.ns import qn
            doc = Document(BytesIO(data))
            # Preserve paragraph/table order, including questions inside table cells.
            parts = []
            for child in doc.element.body:
                if child.tag in {qn("w:p"), qn("w:tbl")}:
                    for paragraph in ([child] if child.tag == qn("w:p") else child.iter(qn("w:p"))):
                        parts.append("".join(t.text or "" for t in paragraph.iter(qn("w:t"))))
            text = "\n".join(parts)
    except DocumentError:
        raise
    except Exception as exc:
        raise DocumentError("The document could not be read. Check that it is a valid, uncorrupted file.") from exc
    if len(text) > MAX_TEXT_CHARS:
        raise DocumentError("Extracted text exceeds the 200,000-character limit.")
    result = normalize_text(text)
    if not result:
        if suffix == ".pdf":
            raise DocumentError("No extractable text found. This may be a scanned PDF; OCR is not included. Upload a text PDF, DOCX or TXT.")
        raise DocumentError("The document contains no readable text.")
    if "\x00" in result:
        raise DocumentError("The document contains binary content instead of readable text.")
    return result

from io import BytesIO
import zipfile
import pytest
import fitz
from docx import Document
from core.document_parser import extract_text, DocumentError
from config import MAX_FILE_BYTES


def test_txt_normalization():
    assert extract_text(b"\xef\xbb\xbfQ1.  Define AI.\r\n\r\nQ2. Explain ML.", "paper.TXT") == "Q1. Define AI.\n\nQ2. Explain ML."


@pytest.mark.parametrize("data,name", [(b"", "a.txt"), (b"  \n ", "a.txt"), (b"wrong", "a.pdf"),
                                      (b"wrong", "a.docx"), (b"test", "a.exe"), (b"\xff\xfe", "a.txt"),
                                      (b"a\x00b", "a.txt"), (b"x" * (MAX_FILE_BYTES + 1), "a.txt")])
def test_bad_inputs(data, name):
    with pytest.raises(DocumentError):
        extract_text(data, name)


def test_pdf_text_and_scanned_warning():
    with fitz.open() as doc:
        page = doc.new_page()
        page.insert_text((40, 60), "Q1. Define machine learning. [2 marks]")
        assert "Define machine learning" in extract_text(doc.tobytes(), "questions.pdf")
    with fitz.open() as doc:
        doc.new_page()
        with pytest.raises(DocumentError, match="OCR"):
            extract_text(doc.tobytes(), "scan.pdf")


def test_docx_paragraph_and_table_order():
    doc = Document()
    doc.add_paragraph("Q1. Define AI.")
    doc.add_table(rows=1, cols=1).cell(0, 0).text = "Q2. Explain ML."
    doc.add_paragraph("Q3. Define SQL.")
    stream = BytesIO()
    doc.save(stream)
    text = extract_text(stream.getvalue(), "paper.docx")
    assert text.index("Q1") < text.index("Q2") < text.index("Q3")

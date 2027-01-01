from io import BytesIO

from docx import Document
from pypdf import PdfReader

from bill_app.editor import recalculate
from bill_app.export import make_pdf, make_word
from bill_app.reader import read_bill
from scripts.make_dummy_bill import make


def exported(tmp_path, extras=(), **changes):
    original = make(tmp_path / "bill.docx").read_bytes()
    bill = read_bill(original)
    items = [{**i, **{e: "note" for e in extras}} for i in bill["items"][:2]]
    rows, total, _ = recalculate(items, extras)
    word, failed = make_word(original, {**bill, **changes, "items": rows,
                                        "extras": list(extras), "total": total})
    return rows, word, failed


def test_word_has_the_edited_figures(tmp_path):
    rows, word, _ = exported(tmp_path)
    saved = read_bill(word)
    assert saved["items"] == rows
    assert str(saved["total"]) == "337250"


def test_letterhead_and_footer_are_kept(tmp_path):
    section = Document(BytesIO(exported(tmp_path)[1])).sections[0]
    assert section.header.paragraphs[0].text == "Example Contractors"
    assert section.footer.paragraphs[0].text == "Office: 1 Example Street"


def test_details_and_added_columns_are_written(tmp_path):
    changes = {"client": "Ms. New Client\nLahore", "project": "New Project",
               "bill_no": "TEST-02", "date": "02-01-2027"}
    _, word, failed = exported(tmp_path, ["Remarks"], **changes)
    saved = read_bill(word)
    assert not failed
    assert {k: saved[k] for k in changes} == changes
    assert saved["extras"] == ["Remarks"] and saved["items"][0]["Remarks"] == "note"


def test_pdf_shows_the_same_figures(tmp_path):
    pdf = make_pdf(exported(tmp_path)[1])
    text = "".join(page.extract_text() for page in PdfReader(BytesIO(pdf)).pages)
    for figure in ("202,500", "134,750", "337,250", "0.34"):
        assert figure in text

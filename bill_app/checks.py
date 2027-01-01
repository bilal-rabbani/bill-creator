from io import BytesIO

from docx import Document


def check_bill(data: bytes) -> int:
    """Return the number of tables, or raise ValueError with a readable message."""
    try:
        document = Document(BytesIO(data))
    except Exception as error:
        raise ValueError("This file could not be opened. Upload a .docx Word file.") from error
    if not document.tables:
        raise ValueError("No table found. Upload a bill that contains an item table.")
    return len(document.tables)

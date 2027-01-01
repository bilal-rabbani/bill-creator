"""Create a fake bill with the same table layout as the real one."""
from pathlib import Path

from docx import Document

ROWS = [
    ("1", "Ceiling Fans", "27 Each", "7500", "202500"),
    ("2", "Brick Work", "550 SFt", "245", "134750"),
    ("3", "Water Proofing", "8200 SFt", "35", "287000"),
]


def make(path="sample_data/dummy_bill.docx"):
    doc = Document()
    doc.sections[0].header.paragraphs[0].text = "Example Contractors"
    doc.sections[0].footer.paragraphs[0].text = "Office: 1 Example Street"
    for line in ("\tTo, Mr. Test Client", "\tTest City\tBill No. : TEST-01", "Project:",
                 "Demo Building          Date: 01-01-2027", "Additional BILL"):
        doc.add_paragraph(line)
    table = doc.add_table(rows=1, cols=5, style="Table Grid")
    for cell, text in zip(table.rows[0].cells, ("S/No", "Description", "Quantity", "Rate", "Amount")):
        cell.text = text
    for row in ROWS:
        for cell, text in zip(table.add_row().cells, row):
            cell.text = text
    last = table.add_row().cells
    last[0].merge(last[3]).text = "Total PKR"
    last[4].text = "624250"
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    doc.save(path)
    return Path(path)


if __name__ == "__main__":
    print(make())

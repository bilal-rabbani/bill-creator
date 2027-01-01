"""Write the edited bill into a copy of the uploaded Word file, and make a PDF."""
import copy
import subprocess
import tempfile
from io import BytesIO
from pathlib import Path

from docx import Document
from docx.oxml.ns import qn
from docx.table import Table, _Cell

from bill_app.editor import CORE, millions, money
from bill_app.reader import find_table, read_header

WIDTHS = {"S/No": 8, "Description": 40, "Quantity": 12, "Unit": 11, "Rate": 13, "Amount": 16}


def replace(document, old, new):
    """Replace text even when Word has split it into pieces; formatting is kept."""
    for paragraph in document.paragraphs:
        parts = list(paragraph._p.iter(qn("w:t")))
        start = "".join(t.text or "" for t in parts).find(old)
        if start < 0:
            continue
        end, position = start + len(old), 0
        for part in parts:
            text = part.text or ""
            a, b = position, position + len(text)
            position = b
            if b <= start or a >= end:
                continue
            part.text = text[:max(start - a, 0)] + (new if a <= start else "") + text[max(end - a, 0):]
            part.set(qn("xml:space"), "preserve")
        return True
    return False


def set_text(tc, text):
    cell = _Cell(tc, None)
    first = cell.paragraphs[0]
    run = next(iter(first._p.iter(qn("w:r"))), None)
    style = run.find(qn("w:rPr")) if run is not None else None
    for paragraph in cell.paragraphs[1:]:
        tc.remove(paragraph._p)
    for child in list(first._p):
        if child.tag != qn("w:pPr"):
            first._p.remove(child)
    new = first.add_run(text)
    if style is not None:
        new._r.insert(0, copy.deepcopy(style))


def make_cell(source, width, text, span=1):
    tc = copy.deepcopy(source)
    properties = tc.get_or_add_tcPr()
    for tag in ("w:gridSpan", "w:vMerge", "w:hMerge"):
        for old in properties.findall(qn(tag)):
            properties.remove(old)
    properties.get_or_add_tcW().set(qn("w:w"), str(width))
    properties.get_or_add_tcW().set(qn("w:type"), "dxa")
    if span > 1:
        properties.get_or_add_gridSpan().val = span
    set_text(tc, text)
    return tc


def make_row(source, cells):
    row = copy.deepcopy(source)
    for tc in row.findall(qn("w:tc")):
        row.remove(tc)
    for cell in cells:
        row.append(cell)
    return row


def rebuild_table(table: Table, bill):
    columns = CORE + bill["extras"]
    rows = table._tbl.tr_lst
    header, total_row = rows[0], rows[-1]
    sample = next((r for r in rows[1:] if len(r.tc_lst) == len(header.tc_lst)), header)
    names = ["".join(t.text or "" for t in tc.iter(qn("w:t"))).replace(" ", "").lower() for tc in header.tc_lst]
    grid = table._tbl.tblGrid
    full = sum(int(g.get(qn("w:w"))) for g in grid.findall(qn("w:gridCol")))
    weights = [WIDTHS.get(c, 15) for c in columns]
    widths = [full * w // sum(weights) for w in weights]

    def source(row, name):
        key = name.replace(" ", "").lower()
        fallback = {"unit": "quantity"}.get(key, "amount")
        return row.tc_lst[names.index(key if key in names else fallback)]

    new_rows = [make_row(header, [make_cell(source(header, c), w, c) for c, w in zip(columns, widths)])]
    for item in bill["items"]:
        new_rows.append(make_row(sample, [make_cell(source(sample, c), w, item[c]) for c, w in zip(columns, widths)]))
    at = columns.index("Amount")
    for label, value in (("Total PKR", money(bill["total"])), ("Total (Millions)", millions(bill["total"]))):
        cells = [make_cell(total_row.tc_lst[0], sum(widths[:at]), label, at),
                 make_cell(total_row.tc_lst[-1], widths[at], value)]
        if bill["extras"]:
            cells.append(make_cell(total_row.tc_lst[-1], sum(widths[at + 1:]), "", len(widths) - at - 1))
        new_rows.append(make_row(total_row, cells))

    for row in rows:
        table._tbl.remove(row)
    for row in new_rows:
        table._tbl.append(row)
    for column in grid.findall(qn("w:gridCol")):
        grid.remove(column)
    for width in widths:
        grid.add_gridCol().set(qn("w:w"), str(width))


def make_word(original: bytes, bill):
    """Return (file bytes, names of header fields that could not be written)."""
    document = Document(BytesIO(original))
    old = read_header(document)
    failed = []
    for key in ("project", "bill_no", "date"):
        if bill[key] != old[key] and not (old[key] and replace(document, old[key], bill[key])):
            failed.append(key)
    before = old["client"].split("\n")
    after = bill["client"].strip().split("\n")
    if before != after:
        after = after[:len(before) - 1] + [", ".join(after[len(before) - 1:])]
        after += [""] * (len(before) - len(after))
        if not all(a and replace(document, a, b) for a, b in zip(before, after)):
            failed.append("client")
    rebuild_table(find_table(document), bill)
    output = BytesIO()
    document.save(output)
    return output.getvalue(), failed


def make_pdf(word: bytes):
    with tempfile.TemporaryDirectory() as folder:
        source = Path(folder, "bill.docx")
        source.write_bytes(word)
        subprocess.run(["soffice", f"-env:UserInstallation=file://{folder}/profile", "--headless",
                        "--convert-to", "pdf", "--outdir", folder, str(source)],
                       check=True, capture_output=True, timeout=180)
        return Path(folder, "bill.pdf").read_bytes()

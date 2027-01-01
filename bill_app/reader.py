"""Read the header details and item table from a Word bill."""
import re
from decimal import Decimal, InvalidOperation
from io import BytesIO

from docx import Document


def number(text):
    try:
        value = Decimal(text.replace(",", "").strip())
    except InvalidOperation:
        return None
    return value if value.is_finite() else None


def split_quantity(text):
    """'27 Each' -> ('27', 'Each'); 'L/S' -> ('', 'L/S')."""
    match = re.match(r"\s*(\d[\d,]*(?:\.\d+)?)\s*(.*)", text, re.S)
    if match:
        return match[1], " ".join(match[2].split())
    return "", text.strip()


def find(pattern, text):
    match = re.search(pattern, text, re.I | re.S)
    return " ".join(match[1].split()) if match else ""


def read_header(document):
    text = "\n".join(p.text.replace("\t", "\n") for p in document.paragraphs)
    bill_no = find(r"Bill\s*No\.?[\s:]*(\S+)", text)
    date = find(r"Date\s*:\s*(\d{1,2}[-./]\d{1,2}[-./]\d{2,4})", text)
    clean = re.sub(r"Bill\s*No\.?[\s:]*\S+|Date\s*:\s*[\d./-]+", "", text, flags=re.I)
    return {
        "client": find(r"\bTo\s*,(.*?)Project\s*:", clean),
        "project": find(r"Project\s*:\s*([^\n]+)", clean),
        "bill_no": bill_no,
        "date": date,
    }


def read_bill(data: bytes):
    document = Document(BytesIO(data))
    for table in document.tables:
        titles = [re.sub(r"\s", "", c.text).lower() for c in table.rows[0].cells]
        if {"description", "quantity", "rate", "amount"} <= set(titles):
            break
    else:
        raise ValueError("No item table with Description, Quantity, Rate and Amount columns was found.")
    column = {name: titles.index(name) for name in ("description", "quantity", "rate", "amount")}
    items, total = [], None
    for row in table.rows[1:]:
        cells = [c.text.strip() for c in row.cells]
        if not any(cells):
            continue
        if any(c.lower().startswith("total") for c in cells):
            if "million" not in " ".join(cells).lower():
                total = number(cells[-1])
            continue
        quantity, unit = split_quantity(cells[column["quantity"]])
        items.append({
            "S/No": cells[0],
            "Description": " ".join(cells[column["description"]].split()),
            "Quantity": quantity,
            "Unit": unit,
            "Rate": cells[column["rate"]],
            "Amount": cells[column["amount"]],
        })
    return {**read_header(document), "items": items, "total": total}


def find_problems(bill):
    problems, previous, total = [], 0, Decimal(0)
    for item in bill["items"]:
        serial = item["S/No"].rstrip(".")
        label = f"S/No {serial or '(blank)'}"
        if serial != str(previous + 1):
            problems.append(f"{label}: expected serial number {previous + 1}.")
        previous = int(serial) if serial.isdecimal() else previous + 1
        quantity, rate, amount = (number(item[k]) for k in ("Quantity", "Rate", "Amount"))
        total += amount or 0
        if quantity is not None and rate is not None and amount != quantity * rate:
            problems.append(f"{label}: amount does not equal quantity × rate.")
    if bill["total"] is None:
        problems.append("No total was found.")
    elif bill["total"] != total:
        problems.append(f"Total on the bill is {bill['total']:,}, but the rows add up to {total:,}.")
    return problems

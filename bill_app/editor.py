"""Apply edits: renumber rows, recalculate amounts and totals."""
from decimal import Decimal, ROUND_HALF_UP

from bill_app.reader import number

CORE = ["S/No", "Description", "Quantity", "Unit", "Rate", "Amount"]


def money(value):
    text = f"{value.quantize(Decimal('0.01'), ROUND_HALF_UP):,.2f}"
    return text.removesuffix(".00")


def clean(value):
    text = "" if value is None else str(value).strip()
    return "" if text.lower() == "nan" else text


def add_column(items, extras, name):
    name = " ".join(name.split())
    if not name or name.lower() in {c.lower() for c in CORE + extras}:
        raise ValueError("Enter a new column name that is not already used.")
    return [{**item, name: ""} for item in items], extras + [name]


def remove_column(items, extras, name):
    if name not in extras:
        raise ValueError("Only added columns can be removed.")
    return [{k: v for k, v in item.items() if k != name} for item in items], [c for c in extras if c != name]


def recalculate(items, extras=()):
    """Return (rows, total, warnings). The input is not changed."""
    rows, warnings, total = [], [], Decimal(0)
    for item in items:
        values = {k: clean(item.get(k)) for k in ["Description", "Quantity", "Unit", "Rate", *extras]}
        if not any(values.values()):
            continue
        serial = len(rows) + 1
        amount = ""
        parsed = {k: number(values[k]) for k in ("Quantity", "Rate")}
        for key, value in parsed.items():
            if values[key] and value is None:
                warnings.append(f"S/No {serial}: {key} '{values[key]}' is not a number.")
        if None not in parsed.values():
            result = (parsed["Quantity"] * parsed["Rate"]).quantize(Decimal("0.01"), ROUND_HALF_UP)
            total += result
            amount = money(result)
        else:
            warnings.append(f"S/No {serial}: amount is blank and not in the total.")
        for key, value in parsed.items():
            if value is not None:
                values[key] = money(value) if key == "Rate" else values[key]
        rows.append({"S/No": str(serial), **{k: values[k] for k in CORE[1:5]},
                     "Amount": amount, **{k: values[k] for k in extras}})
    return rows, total, warnings


def millions(total):
    return f"{(total / 1_000_000).quantize(Decimal('0.01'), ROUND_HALF_UP)}"

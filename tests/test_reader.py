from decimal import Decimal

from bill_app.reader import find_problems, read_bill, split_quantity
from scripts.make_dummy_bill import make


def dummy(tmp_path):
    return read_bill(make(tmp_path / "bill.docx").read_bytes())


def test_header_is_read(tmp_path):
    bill = dummy(tmp_path)
    assert [bill[k] for k in ("client", "project", "bill_no", "date")] == [
        "Mr. Test Client\nTest City", "Demo Building", "TEST-01", "01-01-2027"]


def test_every_row_is_read(tmp_path):
    rows = [list(item.values()) for item in dummy(tmp_path)["items"]]
    assert rows == [
        ["1", "Ceiling Fans", "27", "Each", "7500", "202500"],
        ["2", "Brick Work", "550", "SFt", "245", "134750"],
        ["3", "Water Proofing", "8200", "SFt", "35", "287000"]]
    assert dummy(tmp_path)["total"] == Decimal("624250")


def test_quantity_is_split():
    assert split_quantity("36 Bottles") == ("36", "Bottles")
    assert split_quantity("L/S") == ("", "L/S")


def test_good_bill_has_no_problems(tmp_path):
    assert find_problems(dummy(tmp_path)) == []


def test_mistakes_are_flagged(tmp_path):
    bill = dummy(tmp_path)
    bill["items"][1]["S/No"] = "4"
    bill["items"][2]["Amount"] = "1"
    text = " ".join(find_problems(bill))
    assert "expected serial number 2" in text
    assert "quantity × rate" in text
    assert "rows add up to" in text
